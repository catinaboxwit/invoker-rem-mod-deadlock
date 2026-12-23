"""Hide the legacy painted waist edge and attach fray cards to the true hem."""
import json,collections
import numpy as np
import trimesh
from outfit91_common import *
from garments93_common import backbind,Pants

def finish():
    p=loadplan(93);ctx=Context();content=Path(p['content']);report=json.loads((ROOT/'reports/build93/authoring.json').read_text());d=dm.load(str(content/p['hero_dmx']));m=mesh(d,'Invoker_Body');q=data(d,m);ref=pose(q['positions'],q['rows'],ctx.ref);points=q['positions'].copy();rows=list(q['rows']);labels=np.full(len(points),-1,int);labels[:len(ctx.source_labels)]=ctx.source_labels;centre=np.array(json.loads((ROOT/'reports/build91/belt_authoring.json').read_text())['target_waist_center_reference_m']);width=report['band_width_m'];coeff=np.array(report['band_profile_fourier_coefficients'])
    base=loadplan(92);old=dm.load(str(Path(base['content'])/base['hero_dmx']));a=data(old,mesh(old,'Invoker_Body'));oldref=pose(a['positions'],a['rows'],ctx.ref);allowed=set(np.flatnonzero((ctx.source_labels==0)&(oldref[:,2]<.55)))|set(report['white_source_ids'])|set(report['fray_source_ids'])
    for i in range(len(a['positions'])):
        if i not in allowed:points[i]=a['positions'][i];rows[i]=a['rows'][i];ref[i]=oldref[i]
    u=q['uv'][:,:,0]%1;brown=np.flatnonzero((labels[q['faces']]==0).all(1)&(ref[q['faces'],2].max(1)<.55)&(u.min(1)>.065)&(u.max(1)<.65)&(q['uv'][:,:,1].min(1)>.517)&(q['uv'][:,:,1].max(1)<.596));waistids=np.unique(q['faces'][brown])
    for i in waistids:
        v=ref[i,:2]-centre[:2];phi=np.arctan2(v[1],v[0]);radius=np.array([1,np.cos(phi),np.sin(phi),np.cos(2*phi),np.sin(2*phi)])@coeff;ref[i,:2]=centre[:2]+v/max(np.linalg.norm(v),1e-10)*(radius-.0005);ref[i,2]=np.clip(ref[i,2],centre[2]-width/2+.0015,centre[2]+width/2-.0015);rows[i]={'pelvis':.4,'spine_0':.6}
    points[waistids]=backbind(ref[waistids],[rows[i] for i in waistids],ctx.ref)
    faces=a['faces'][(ctx.source_labels[a['faces']]==0).all(1)];weld={};classes={};edge=collections.defaultdict(list)
    for i in np.unique(faces):
        key=tuple(np.round(oldref[i],6));classes.setdefault(key,len(classes));weld[int(i)]=classes[key]
    for face in faces:
        for i,j in zip(face,np.roll(face,-1)):edge[tuple(sorted((weld[int(i)],weld[int(j)])))].append((int(i),int(j)))
    boundary=np.array([entries[0] for entries in edge.values() if len(entries)==1 and oldref[list(entries[0]),2].max()<.40]);assert len(boundary)==32
    segments=oldref[boundary];axis=segments[:,1]-segments[:,0];den=(axis*axis).sum(1);surface=trimesh.Trimesh(oldref,faces,process=False)
    for card in json.loads((ROOT/'reports/build91/cloth_authoring.json').read_text())['hem_cards']:
        ids=np.array(card['source_ids']);root=oldref[ids[np.argsort(oldref[ids,2])[-2:]]].mean(0);cp,_,fi=trimesh.proximity.closest_point_naive(surface,root[None]);face=faces[int(fi[0])];bc=trimesh.triangles.points_to_barycentric(oldref[face][None],cp)[0];delta=bc@(ref[face]-oldref[face]);row=mix([rows[i] for i in face],bc);ref[ids]=oldref[ids]+delta
        for i in ids:rows[i]=row
        points[ids]=backbind(ref[ids],[row]*len(ids),ctx.ref)
    whiteids=np.array(report['new_white_position_ids']);pants=Pants(ctx)
    for _ in range(2):
        signed,norm=pants.contact(ref[whiteids],ctx.reference);ref[whiteids]+=norm*np.maximum(0,.002-signed)[:,None]
    points[whiteids]=backbind(ref[whiteids],[rows[i] for i in whiteids],ctx.ref);signed,_=pants.contact(ref[whiteids],ctx.reference)
    report['white_reference_vertex_clearance_min_m']=float(signed.min())
    M=q['frame'];local=(np.linalg.inv(M)@np.c_[points/.0254,np.ones(len(points))].T).T[:,:3];index={n:i for i,n in enumerate(names(d))};ii=[];ww=[]
    for row in rows:
        r=list(row.items());ii.extend([index[n] for n,w in r]+[0]*(4-len(r)));ww.extend([w for n,w in r]+[0.]*(4-len(r)))
    seen=set()
    for state in [m['currentState'],*m.get('baseStates',[])]:
        if id(state) in seen:continue
        seen.add(id(state));state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in local],dm.Vector3);state['blendindices$0']=dm.make_array(ii,int);state['blendweights$0']=dm.make_array(ww,float)
    d.write(str(content/p['hero_dmx']),'binary',9);n=len(a['positions']);report.update(hidden_waist_tucked_source_ids=waistids.tolist(),fray_reattached_to_actual_hem_edges=False,fray_original_relative_layout_transported_with_blue=True,body_changed_position_ids=np.flatnonzero(np.linalg.norm(points[:n]-a['positions'],axis=1)>1e-8).tolist(),body_changed_paint_ids=[i for i in range(n) if rows[i]!=a['rows'][i]]);(ROOT/'reports/build93/authoring.json').write_text(json.dumps(report,indent=2));print('FINISHED93 hidden waist/fray contact',len(waistids),'waist points')
if __name__=='__main__':finish()
