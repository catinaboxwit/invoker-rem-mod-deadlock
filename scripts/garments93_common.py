"""Offline tailoring helpers; no native solver or game state changes."""
import numpy as np
from outfit91_common import *
from trimesh.triangles import closest_point
from scipy.optimize import minimize

def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)

def rays(origins,directions,tri,nearest=False):
    depth=[];indices=[];bary=[];a=tri[:,0];e1=tri[:,1]-a;e2=tri[:,2]-a
    for start in range(0,len(origins),32):
        o=origins[start:start+32];d=directions[start:start+32];h=np.cross(d[:,None],e2[None]);det=np.einsum('tj,ntj->nt',e1,h);good=abs(det)>1e-11;inv=np.divide(1.,det,out=np.zeros_like(det),where=good);s=o[:,None]-a[None];u=np.einsum('ntj,ntj->nt',s,h)*inv;q=np.cross(s,e1[None]);v=np.einsum('nj,ntj->nt',d,q)*inv;t=np.einsum('tj,ntj->nt',e2,q)*inv;good&=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)&(t>1e-6)&(t<1.2);values=np.where(good,t,-np.inf);ii=values.argmax(1)
        if nearest:
            first=np.where(good,t,np.inf);ii=first.argmin(1);values=np.where(np.isfinite(first),first,-np.inf)
        for k,j in enumerate(ii):depth.append(float(values[k,j]));indices.append(int(j));bary.append([1-float(u[k,j])-float(v[k,j]),float(u[k,j]),float(v[k,j])])
    return np.array(depth),np.array(indices),np.array(bary)

def backbind(points,rows,ref):return np.einsum('nij,nj->ni',np.linalg.inv(skin_matrices(rows,ref)),np.c_[points,np.ones(len(points))])[:,:3]

def hem_row(point,waist):
    z=point[2];depth=float(smooth((waist+.065-z)/.17));side=float(smooth((point[1]+.07)/.14));leg=.97*depth*float(smooth(abs(point[1])/.065));spine=.60*(1-depth)**2
    return quantize({'spine_0':spine,'pelvis':1-spine-leg,'leg_upper_L':leg*side,'leg_upper_R':leg*(1-side)})

def subdivide_white(doc,mesh_,labels,ref,levels=2):
    """Add bendable topology only to the three isolated white panels."""
    labels=list(labels)
    for level in range(levels):
        q=data(doc,mesh_);st=mesh_['currentState'];points=list(q['positions']);rows=list(q['rows']);positions_ref=list(pose(q['positions'],q['rows'],ref));cache={};newsets=[];cornerpi=[];cornerni=[];cornerui=[];uvs=list(st['texcoord$0']);ns=list(st['normal$0']);pi=np.array(st['position$0Indices']);ni=np.array(st['normal$0Indices']);ui=np.array(st['texcoord$0Indices']);sourceuv=np.array(st['texcoord$0']);sourcenorm=np.array(st['normal$0'])
        for fs in mesh_['faceSets']:
            output=[];poly=[]
            for corner in fs['faces']:
                if corner>=0:poly.append(int(corner));continue
                assert len(poly)==3
                ids=pi[poly];tex=sourceuv[ui[poly]];norm=sourcenorm[ni[poly]];spec=[(int(ids[k]),tex[k],norm[k]) for k in range(3)]
                if len({labels[int(i)] for i in ids})==1 and labels[int(ids[0])] in (4,6,7):
                    for a,b in ((0,1),(1,2),(2,0)):
                        key=tuple(sorted((int(ids[a]),int(ids[b]))))
                        if key not in cache:
                            row=mix([rows[key[0]],rows[key[1]]],[.5,.5]);pr=(positions_ref[key[0]]+positions_ref[key[1]])/2;cache[key]=len(points);points.append(backbind(np.asarray(pr)[None],[row],ref)[0]);rows.append(row);positions_ref.append(pr);labels.append(labels[key[0]])
                        n=(norm[a]+norm[b])/2;n/=max(np.linalg.norm(n),1e-10);spec.append((cache[key],(tex[a]+tex[b])/2,n))
                    triangles=((0,3,5),(3,1,4),(5,4,2),(3,4,5))
                else:triangles=((0,1,2),)
                for tri in triangles:
                    for k in tri:
                        i,t,n=spec[k];output.append(len(cornerpi));cornerpi.append(i);cornerui.append(len(uvs));uvs.append(dm.Vector2(t.tolist()));cornerni.append(len(ns));ns.append(dm.Vector3(n.tolist()))
                    output.append(-1)
                poly=[]
            newsets.append(output)
        local=(np.linalg.inv(q['frame'])@np.c_[np.array(points)/.0254,np.ones(len(points))].T).T[:,:3];idx={n:i for i,n in enumerate(names(doc))};ii=[];ww=[]
        for row in rows:
            rr=list(row.items());ii.extend([idx[n] for n,w in rr]+[0]*(4-len(rr)));ww.extend([w for n,w in rr]+[0.]*(4-len(rr)))
        seen=set()
        for state in [mesh_['currentState'],*mesh_.get('baseStates',[])]:
            if id(state) in seen:continue
            seen.add(id(state));state['position$0']=dm.make_array([dm.Vector3(p.tolist()) for p in local],dm.Vector3);state['position$0Indices']=dm.make_array(cornerpi,int);state['texcoord$0']=dm.make_array(uvs,dm.Vector2);state['texcoord$0Indices']=dm.make_array(cornerui,int);state['normal$0']=dm.make_array(ns,dm.Vector3);state['normal$0Indices']=dm.make_array(cornerni,int);state['blendindices$0']=dm.make_array(ii,int);state['blendweights$0']=dm.make_array(ww,float)
        for fs,newfaces in zip(mesh_['faceSets'],newsets):fs['faces']=dm.make_array(newfaces,int)
    return np.array(labels)

class Pants:
    def __init__(self,ctx):
        self.ctx=ctx;self.faces={};g=ctx.g;p=ctx.body
        self.surfaces={}
        for side in ('L','R'):
            support=np.array([sum(float(w) for j,w in zip(ii,ww) if g.nodes[p['joints'][int(j)]]['name']=='leg_upper_'+side) for ii,ww in zip(p['ids'],p['weights'])]);faces=ctx.pantsfaces[(support[ctx.pantsfaces]>.2).any(1)];faces=faces[ctx.reference['body'][faces].mean(1)[:,2]>.16];self.faces[side]=faces
    def contact(self,points,sample):
        key=(sample['clip'],sample['time'])
        if key not in self.surfaces:
            tri=sample['body'][self.ctx.pantsfaces];self.surfaces[key]=(tri,cKDTree(tri.mean(1)))
        tri,tree=self.surfaces[key];_,ii=tree.query(points,k=48);tt=tri[ii];pp=np.broadcast_to(points[:,None],tt.shape[:2]+(3,));cp=closest_point(tt.reshape(-1,3,3),pp.reshape(-1,3)).reshape(len(points),48,3);distance=np.linalg.norm(cp-points[:,None],axis=2);j=distance.argmin(1);nearest=cp[np.arange(len(points)),j];unsigned=distance[np.arange(len(points)),j];winding=[]
        for start in range(0,len(points),32):
            vectors=tri[None]-points[start:start+32,None,None];a,b,c=vectors[:,:,0],vectors[:,:,1],vectors[:,:,2];la=np.linalg.norm(a,axis=2);lb=np.linalg.norm(b,axis=2);lc=np.linalg.norm(c,axis=2);num=np.einsum('ntj,ntj->nt',a,np.cross(b,c));den=la*lb*lc+np.einsum('ntj,ntj->nt',a,b)*lc+np.einsum('ntj,ntj->nt',b,c)*la+np.einsum('ntj,ntj->nt',c,a)*lb;winding.extend((np.arctan2(num,den).sum(1)/(2*np.pi)).tolist())
        inside=abs(np.array(winding))>.5;normal=(points-nearest)/np.maximum(unsigned[:,None],1e-10);normal[inside]*=-1;signed=unsigned.copy();signed[inside]*=-1
        return signed,normal
    def query(self,points,sample,sides):
        result=np.full(len(points),-np.inf);dirs=np.zeros_like(points);radii=np.zeros(len(points));origins=np.zeros_like(points)
        for side in ('L','R'):
            ids=np.flatnonzero(sides==side)
            if not len(ids):continue
            world=sample['world'];align=sample['align'];hip=(align@world[self.ctx.g.names['leg_upper_'+side]])[:3,3];knee=(align@world[self.ctx.g.names['leg_lower_'+side]])[:3,3];axis=knee-hip;length=np.linalg.norm(axis);axis/=length;t=(points[ids]-hip)@axis;origin=hip+t[:,None]*axis;delta=points[ids]-origin;radius=np.linalg.norm(delta,axis=1);direction=delta/np.maximum(radius[:,None],1e-10);surface,_,_=rays(origin,direction,sample['body'][self.faces[side]],nearest=True);surface[(t<-.015)|(t>length+.025)]=-np.inf;result[ids]=surface;radii[ids]=radius;dirs[ids]=direction;origins[ids]=origin
        return result,radii,dirs,origins

def fit_hem(points,rows,active,margin,ctx,pants,iterations=8):
    selected=np.array(sorted(active),int);bones=['pelvis','spine_0','leg_upper_L','leg_upper_R'];ref0=pose(points[selected],[rows[i] for i in selected],ctx.ref);history=[];best=float('inf');best_points=points[selected].copy();best_rows=[rows[i].copy() for i in selected]
    for iteration in range(iterations):
        rr=[rows[i] for i in selected];ref=pose(points[selected],rr,ctx.ref);ar=skin_matrices(rr,ctx.ref);invref=np.linalg.inv(ar);b4=np.c_[points[selected],np.ones(len(selected))];jrows=[];gaps=[]
        rbone=np.array([ctx.ref[n] for n in bones]);rpoints=np.einsum('kij,nj->nki',rbone,b4)
        for sample in ctx.bank:
            m=skin_matrices(rr,sample['deltas']);pp=np.einsum('nij,nj->ni',m,b4)[:,:3];signed,normal=pants.contact(pp,sample);transport=m@invref;pbone=np.array([sample['deltas'][n] for n in bones]);pb=np.einsum('kij,nj->nki',pbone,b4);derivative=pb-np.einsum('nij,nkj->nki',transport,rpoints);jr=np.einsum('ni,nij->nj',normal,transport[:,:3,:3]);jw=np.einsum('ni,nki->nk',normal,derivative[:,:,:3]);jrows.append(np.c_[jr,jw]);gaps.append(signed)
        J=np.array(jrows);gap=np.array(gaps);severity=float(np.maximum(0,margin-gap).max());history.append(severity);print('HEM OPT',len(selected),'iter',iteration,'max penetration+margin mm',severity*1000,flush=True)
        if severity<best:best=severity;best_points=points[selected].copy();best_rows=[rows[i].copy() for i in selected]
        if severity<.0005:break
        for k,i in enumerate(selected):
            if (gap[:,k]>=margin).all():continue
            w=np.array([rows[i].get(n,0) for n in bones]);A=J[:,k];distance=gap[:,k]-margin
            def objective(x):
                violation=np.minimum(0,distance+A@x);cost=float(violation@violation+.04*(x[:3]@x[:3])+.000006*(x[3:]@x[3:]));grad=2*A.T@violation;grad[:3]+=.08*x[:3];grad[3:]+=.000012*x[3:];return cost,grad
            bounds=[(-.012,.012)]*3+[(max(-v,-.25),min(1-v,.25)) for v in w];result=minimize(objective,np.zeros(7),jac=True,bounds=bounds,constraints=[{'type':'eq','fun':lambda x:float(x[3:].sum()),'jac':lambda x:np.r_[np.zeros(3),np.ones(4)]}],method='SLSQP',options={'maxiter':70,'ftol':1e-11});x=result.x;newref=ref[k]+x[:3];offset=newref-ref0[k];length=np.linalg.norm(offset)
            if length>.04:newref=ref0[k]+offset*.04/length
            rows[i]=quantize(dict(zip(bones,np.maximum(0,w+x[3:]))));points[i]=backbind(newref[None],[rows[i]],ctx.ref)[0]
    points[selected]=best_points
    for i,row in zip(selected,best_rows):rows[i]=row
    return history
