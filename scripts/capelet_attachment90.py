"""Fit hidden short/long attachment edges below their moving capelet surface."""
import json,copy
import numpy as np
from scipy.optimize import minimize,LinearConstraint,Bounds,linprog
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from cape_support75 import constrained_worlds
from back_pocket78 import smooth

def mesh_data(mesh):
    s=mesh['currentState'];p=np.array(s['position$0'])*.0254;pi=np.array(s['position$0Indices']);faces=[]
    for fs in mesh['faceSets']:
        face=[]
        for c in fs['faces']:
            if c>=0:face.append(int(c));continue
            for i in range(1,len(face)-1):faces.append(pi[[face[0],face[i],face[i+1]]])
            face=[]
    return {'positions':p,'faces':np.array(faces),'ids':np.array(s['blendindices$0']).reshape(-1,int(s['jointCount'])),'weights':np.array(s['blendweights$0']).reshape(-1,int(s['jointCount']))}

def roof_hits(tri,points):
    uv=tri[:,:,:2];a=uv[:,1]-uv[:,0];b=uv[:,2]-uv[:,0];det=a[:,0]*b[:,1]-a[:,1]*b[:,0];valid=abs(det)>1e-12;det=np.where(valid,det,1);q=points[:,None,:2]-uv[None,:,0]
    u=(q[:,:,0]*b[None,:,1]-q[:,:,1]*b[None,:,0])/det;v=(a[None,:,0]*q[:,:,1]-a[None,:,1]*q[:,:,0])/det
    hit=valid[None,:]&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001);z=tri[None,:,0,2]+u*(tri[None,:,1,2]-tri[None,:,0,2])+v*(tri[None,:,2,2]-tri[None,:,0,2]);depth=np.where(hit,z,np.inf);index=depth.argmin(1);row=np.arange(len(points));return depth[row,index],index,np.c_[1-u[row,index]-v[row,index],u[row,index],v[row,index]]

def load():
    p=json.loads((ROOT/'config/runtime_v89_plan.json').read_text());d=dm.load(str(__import__('pathlib').Path(p['content'])/p['hero_dmx']));meshes={m.name:m for m in d.elements if m.type=='DmeMesh'};names=[j.name for j in next(e for e in d.elements if e.type=='DmeModel')['jointList']]
    capelet=mesh_data(meshes['PersonaCape60_CollarBowTie']);components=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_shoulder']['components'];ids=np.r_[*[c['ids'] for c in components if c['component'] in (0,1)]];faces=capelet['faces'][np.isin(capelet['faces'],ids).all(1)];tri=capelet['positions'][faces];capelet['faces']=faces[(tri.mean(1)[:,0]<-.04)&(tri.mean(1)[:,2]<1.02)]
    return p,d,meshes,names,capelet

def fit(part,capelet,mode='barycentric'):
    result=copy.deepcopy(part);points=part['positions'];used=np.unique(part['faces']);height,face,bary=roof_hits(capelet['positions'][capelet['faces']],points[used]);gap=height-points[used,2]
    # Only the upper attachment zone, smoothly fading into the existing cloth.
    blend=(1-smooth((gap-.025)/.115))*smooth((points[used,2]-.67)/.06);blend[~np.isfinite(gap)]=0
    active=used[blend>1e-7];factors=np.zeros(len(points));factors[used]=blend
    required=np.zeros(len(points));required[used]=np.where(np.isfinite(gap),np.maximum(0,.012-gap),0)*smooth((points[used,2]-.69)/.055)
    required[factors==0]=0;drop=required.copy();neighbors={int(i):set() for i in used}
    for a,b,c in part['faces']:
        neighbors[int(a)].update((int(b),int(c)));neighbors[int(b)].update((int(a),int(c)));neighbors[int(c)].update((int(a),int(b)))
    for _ in range(8):
        previous=drop.copy()
        for i in active:
            mean=np.mean([previous[j] for j in neighbors[int(i)]])
            drop[i]=max(required[i],(.4*previous[i]+.6*mean)*factors[i])
    result['positions'][active,2]-=drop[active]
    capeids=np.unique(capelet['faces']);tree=cKDTree(capelet['positions'][capeids])
    for j,i in enumerate(used):
        alpha=blend[j]
        if alpha<=1e-7:continue
        bag={}
        for bone,w in zip(part['ids'][i],part['weights'][i]):bag[int(bone)]=bag.get(int(bone),0.)+(1-alpha)*float(w)
        if mode=='nearest':
            _,near=tree.query(points[i]);sources=[int(capeids[near])];amounts=[1.]
        else:sources=capelet['faces'][face[j]];amounts=bary[j]
        for vi,amount in zip(sources,amounts):
            for bone,w in zip(capelet['ids'][vi],capelet['weights'][vi]):bag[int(bone)]=bag.get(int(bone),0.)+alpha*float(amount*w)
        row=sorted(((bone,max(0,w)) for bone,w in bag.items() if w>1e-8),key=lambda x:-x[1])[:4];total=sum(w for bone,w in row)
        result['ids'][i]=[bone for bone,w in row]+[0]*(4-len(row));result['weights'][i]=[w/total for bone,w in row]+[0.]*(4-len(row))
    return result,{'active_source_ids':active.tolist(),'position_changed_ids':np.flatnonzero(drop>1e-8).tolist(),'rest_above_capelet_before':int((gap<0).sum()),'maximum_tuck_cm':float(drop.max()*100),'blend':factors.tolist()}

def pose(part,deltas):
    out=np.zeros_like(part['positions']);p=np.c_[part['positions'],np.ones(len(out))]
    for k in range(4):out+=part['weights'][:,k,None]*np.einsum('nij,nj->ni',deltas[part['ids'][:,k]],p)[:,:3]
    return out

def refine(original,candidate,info,capelet,poses):
    """Small, smooth front/down seam adjustment constrained by sampled poses."""
    active=np.array(info['active_source_ids']);count=len(active);lookup={int(i):j for j,i in enumerate(active)};candidate['positions']=original['positions'].copy()
    hessian=np.eye(2*count);edges=np.unique(np.sort(np.r_[original['faces'][:,[0,1]],original['faces'][:,[1,2]],original['faces'][:,[2,0]]],axis=1),axis=0)
    for a,b in edges:
        for dim in (0,1):
            ia=lookup.get(int(a));ib=lookup.get(int(b))
            if ia is not None:hessian[2*ia+dim,2*ia+dim]+=.5
            if ib is not None:hessian[2*ib+dim,2*ib+dim]+=.5
            if ia is not None and ib is not None:hessian[2*ia+dim,2*ib+dim]-=.5;hessian[2*ib+dim,2*ia+dim]-=.5
    # Root vertices plus centers/edge midpoints catch slivers between vertices.
    samples=[([int(i)],[1.]) for i in active]
    for face in original['faces']:
        if not any(int(i) in lookup for i in face):continue
        samples.append((face.tolist(),[1/3]*3))
        for a,b in ((0,1),(1,2),(2,0)):samples.append(([int(face[a]),int(face[b])],[.5,.5]))
    rows=[];upper=[];row_meta=[];solution=np.zeros(2*count);history=[];equalities=[];coincident={}
    for vi in active:
        key=tuple(np.round(original['positions'][vi],6))
        if key in coincident:
            for axis in (0,1):
                row=np.zeros(2*count);row[2*lookup[int(vi)]+axis]=1;row[2*lookup[coincident[key]]+axis]=-1;equalities.append(row)
        else:coincident[key]=int(vi)
    # Keep a stable original surface projection for every adjusted triangle.
    # Y is fixed, so both its YZ and XY signed areas are linear in our unknowns.
    # This prevents a tucked upper corner from folding over its lower neighbor.
    for face in original['faces']:
        if not any(int(vi) in lookup for vi in face):continue
        pts=original['positions'][face];normal=np.cross(pts[1]-pts[0],pts[2]-pts[0]);axis=0 if abs(normal[0])>=abs(normal[2]) else 2
        if abs(normal[axis])<.1*np.linalg.norm(normal):continue
        y=pts[:,1];gradient=np.array([y[2]-y[1],y[0]-y[2],y[1]-y[0]])
        if axis==2:gradient=-gradient
        row=np.zeros(2*count)
        for vi,g in zip(face,gradient):
            index=lookup.get(int(vi))
            if index is not None:row[2*index+(1 if axis==0 else 0)]=-np.sign(normal[axis])*g
        rows.append(row);upper.append(float(.90*abs(normal[axis])));row_meta.append(('surface_projection',0,face.tolist()))
    banks=[]
    for clip,time,deltas in poses:
        tri=pose(capelet,deltas)[capelet['faces']];transforms=np.zeros((len(original['positions']),4,4))
        for k in range(4):transforms+=candidate['weights'][:,k,None,None]*deltas[candidate['ids'][:,k]]
        banks.append((clip,time,tri,transforms))
    for iteration in range(7):
        violations=0
        for clip,time,tri,matrices in banks:
            pp=np.einsum('nij,nj->ni',matrices,np.c_[candidate['positions'],np.ones(len(candidate['positions']))])[:,:3]
            points=np.array([np.array(ws)@pp[ii] for ii,ws in samples]);height,faces,bary=roof_hits(tri,points)
            for j in np.flatnonzero(np.isfinite(height)):
                triangle=tri[faces[j]];normal=np.cross(triangle[1]-triangle[0],triangle[2]-triangle[0]);normal/=np.linalg.norm(normal)
                if normal[2]<0:normal=-normal
                penetration=float(normal@(points[j]-triangle[0])+.001)
                if penetration<=.00005:continue
                row=np.zeros(2*count)
                for vi,amount in zip(*samples[j]):
                    index=lookup.get(int(vi))
                    if index is None:continue
                    row[2*index]+=float(amount)*(normal@matrices[vi,:3,0]);row[2*index+1]+=float(amount)*(normal@matrices[vi,:3,2])
                if not np.linalg.norm(row)>1e-10:continue
                rows.append(row);upper.append(float(row@solution-penetration));row_meta.append((clip,time,samples[j]));violations+=1
        if not violations:break
        constraints=[LinearConstraint(np.array(rows),np.full(len(rows),-np.inf),np.array(upper))];bounds=Bounds(np.tile([-.04,-.06],count),np.tile([.04,0.],count))
        if equalities:constraints.append(LinearConstraint(np.array(equalities),0.,0.))
        feasible=linprog(np.zeros(2*count),A_ub=np.array(rows),b_ub=np.array(upper),A_eq=np.array(equalities) if equalities else None,b_eq=np.zeros(len(equalities)) if equalities else None,bounds=list(zip(bounds.lb,bounds.ub)),method='highs')
        if not feasible.success:
            relaxed=linprog(np.r_[np.zeros(2*count),1.],A_ub=np.c_[rows,-np.ones(len(rows))],b_ub=np.array(upper),A_eq=np.c_[equalities,np.zeros(len(equalities))] if equalities else None,b_eq=np.zeros(len(equalities)) if equalities else None,bounds=list(zip(bounds.lb,bounds.ub))+[(0,None)],method='highs')
            worst=np.argsort(np.array(rows)@relaxed.x[:-1]-upper)[-5:]
            raise AssertionError(('no feasible bounded seam fit',float(relaxed.x[-1]),[row_meta[i] for i in worst]))
        result=minimize(lambda x:float(1000*x@hessian@x),feasible.x,jac=lambda x:2000*hessian@x,method='SLSQP',bounds=bounds,constraints=constraints,options={'maxiter':240,'ftol':1e-7})
        history.append({'iteration':iteration,'constraints':len(rows),'success':bool(result.success),'message':result.message,'maximum_constraint_violation_m':float(np.max(np.array(rows)@result.x-upper))})
        assert history[-1]['maximum_constraint_violation_m']<1e-7,history[-1]
        solution=result.x;candidate['positions']=original['positions'].copy();candidate['positions'][active,0]+=solution[0::2];candidate['positions'][active,2]+=solution[1::2]
    info['refinement']=history;info['position_changed_ids']=np.flatnonzero(np.linalg.norm(candidate['positions']-original['positions'],axis=1)>1e-8).tolist();info['maximum_tuck_cm']=float(-solution[1::2].min()*100);info['maximum_frontward_cm']=float(solution[0::2].max()*100)
    return candidate,info

def bank(names):
    g=Gltf(ROOT/'assets/compiled_review/v89_garments.gltf');sk=json.loads((ROOT/'reports/v89_model.json').read_text())['m_modelSkeleton'];frame=bind_world(sk)[sk['m_boneName'].index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);valid=[i for i,n in enumerate(names) if n in g.names];joints=[g.names[names[i]] for i in valid];restinv=np.linalg.inv(g.rest[joints]);rows=[]
    for clip in g.anim:
        end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
        for time in np.linspace(0,end,3):
            w=constrained_worlds(g,clip,time);alignment=frame@g.rest[g.names['spine_3']]@np.linalg.inv(w[g.names['spine_3']]);deltas=np.tile(np.eye(4),(len(names),1,1));deltas[valid]=alignment@w[joints]@restinv@np.linalg.inv(frame);rows.append((clip,float(time),deltas))
    return rows

if __name__=='__main__':
    p,d,meshes,names,capelet=load();poses=bank(names);out=ROOT/'reports/build90';out.mkdir(exist_ok=True);records=[];arrays={}
    for name in ('DetachedShort72','PersonaCape60_Main'):
        original=mesh_data(meshes[name]);candidate,info=fit(original,capelet,mode='nearest' if name=='DetachedShort72' else 'barycentric');candidate,info=refine(original,candidate,info,capelet,poses);active=np.array(info['active_source_ids']);results=[]
        for clip,time,deltas in poses:
            tri=pose(capelet,deltas)[capelet['faces']];r={'clip':clip,'time':time}
            for label,part in [('before',original),('after',candidate)]:
                points=pose(part,deltas)[active];height,_,_=roof_hits(tri,points);hit=np.isfinite(height);gap=height[hit]-points[hit,2];r[label]={'covered':int(hit.sum()),'above':int((gap<0).sum()),'minimum_cm':float(gap.min()*100) if len(gap) else None}
            results.append(r)
        record={'mesh':name,**info,'pose_rows':results};records.append(record);arrays[name+'_positions']=candidate['positions'];arrays[name+'_ids']=candidate['ids'];arrays[name+'_weights']=candidate['weights']
        print(name,'active',len(active),'max tuck',info['maximum_tuck_cm'],'before/after above',sum(r['before']['above'] for r in results),sum(r['after']['above'] for r in results),'worst after cm',min(r['after']['minimum_cm'] for r in results if r['after']['minimum_cm'] is not None),flush=True)
    (out/'attachment_search.json').write_text(json.dumps({'baseline':89,'pose_samples':len(poses),'native_cloth_simulated':False,'parts':records},indent=2))
    np.savez(out/'attachment_fit.npz',**arrays)
