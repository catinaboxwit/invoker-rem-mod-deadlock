"""Compare original Persona shirt fitting and current upper-back mesh/paint."""
import json,collections
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from v23_native import dm,transform
g=Gltf(ROOT/'assets/compiled_review/v77_garments.gltf');body=next(x for x in g.primitives if x['material']=='invoker_kid_body' and len(x['positions'])>2000);og=Gltf(ROOT/'assets/invoker_persona/full/invoker_kid.gltf');original=og.primitives[0];s=json.loads((ROOT/'reports/v77_model.json').read_text())['m_modelSkeleton'];nb=bind_world(s);names=s['m_boneName'];frame=nb[names.index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);native=(frame@np.c_[body['positions'],np.ones(len(body['positions']))].T).T[:,:3]
torso=np.array([g.nodes[j]['name'] in ('pelvis','spine_0','spine_1','spine_2','spine_3','neck_0') for j in body['joints']]);wt=(torso[body['ids']]*body['weights']).sum(1);region=(wt>.8)&(native[:,0]<-.135)&(abs(native[:,1])<.205)&(native[:,2]>.65)&(native[:,2]<.89);selected=np.flatnonzero(region)
source_axis=np.eye(4);source_axis[:3,:3]=np.array([[0,0,1],[1,0,0],[0,1,0]]);sourcebind={n:source_axis@og.rest[i] for n,i in og.names.items()};targetbind={n:nb[i] for i,n in enumerate(names)};common=set(sourcebind)&set(targetbind);ends={'pelvis':'spine_0','spine_0':'spine_1','spine_1':'spine_2','spine_2':'spine_3','spine_3':'neck_0','neck_0':'head'}
for side in ('L','R'):ends.update({f'clavicle_{side}':f'arm_upper_{side}',f'arm_upper_{side}':f'arm_lower_{side}',f'arm_lower_{side}':f'hand_{side}'})
fits={}
for n in common:
 a,b=sourcebind[n][:3,3],targetbind[n][:3,3];endpoint=ends.get(n);parent=og.nodes[og.parents[og.names[n]]].get('name') if og.names[n] in og.parents else None
 if endpoint in common:sv=sourcebind[endpoint][:3,3]-a;tv=targetbind[endpoint][:3,3]-b
 elif parent in common:sv=a-sourcebind[parent][:3,3];tv=b-targetbind[parent][:3,3]
 else:sv=tv=np.array([0.,0.,1.])
 if np.linalg.norm(sv)<1e-7 or np.linalg.norm(tv)<1e-7:linear=.44*np.eye(3)
 else:
  axis=sv/np.linalg.norm(sv);rotation=Rotation.align_vectors([tv/np.linalg.norm(tv)],[axis])[0].as_matrix();linear=rotation@(.44*np.eye(3)+(np.linalg.norm(tv)/np.linalg.norm(sv)-.44)*np.outer(axis,axis))
 m=np.eye(4);m[:3,:3]=linear;m[:3,3]=b-linear@a;fits[n]=m
def anchor(name):
 if name.startswith('deltoid_0_'):return 'arm_upper_'+name[-1]
 while name not in common:name=og.nodes[og.parents[og.names[name]]]['name']
 return name
src=(source_axis@np.c_[original['positions'],np.ones(len(original['positions']))].T).T;expected=np.zeros((len(src),3))
for k in range(4):
 for j in np.unique(original['ids'][:,k]):
  n=og.nodes[original['joints'][j]]['name'];mask=original['ids'][:,k]==j;expected[mask]+=original['weights'][mask,k,None]*(fits[anchor(n)]@src[mask].T).T[:,:3]
distance,uv_indices=cKDTree(original['uv']).query(body['uv'][selected],k=12);mapping=[]
for i,dist,ids in zip(selected,distance,uv_indices):
 candidates=ids[dist<2e-5];assert len(candidates);mapping.append(int(candidates[np.argmin(np.linalg.norm(expected[candidates]-native[i],axis=1))]))
mapping=np.array(mapping);diff=(native[selected]-expected[mapping])*100;pose_errors=[];paint=[]
for i,j in zip(selected,mapping):
 a={g.nodes[body['joints'][int(k)]]['name']:float(w) for k,w in zip(body['ids'][i],body['weights'][i]) if w>1e-7};b={}
 for k,w in zip(original['ids'][j],original['weights'][j]):
  if w>1e-7:n=anchor(og.nodes[original['joints'][int(k)]]['name']);b[n]=b.get(n,0)+float(w)
 paint.append(sum(abs(a.get(n,0)-b.get(n,0)) for n in set(a)|set(b)))
plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (46,77)};docs={v:dm.load(str(Path(p['content'])/p['hero_dmx'])) for v,p in plans.items()};meshes={v:next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Body') for v,d in docs.items()};cur=np.array(meshes[77]['currentState']['position$0']);dag=next(e for e in docs[77].elements if e.type=='DmeDag' and e.get('shape')==meshes[77]);bodyframe=transform(dag['transform']);cur_native=(bodyframe@np.c_[cur,np.ones(len(cur))].T).T[:,:3]*.0254;dd,sourceids=cKDTree(cur_native).query(native[selected]);assert dd.max()<3e-6
ref=np.array(meshes[46]['currentState']['position$0']);history=np.linalg.norm(cur[sourceids]-ref[sourceids],axis=1)*2.54
faces=body['faces'][region[body['faces']].all(1)];tri=native[faces];area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2;keys=collections.Counter(tuple(sorted(tuple(np.round(v,6)) for v in t)) for t in tri)
# Compare original paint against the current garment on the same fitted rest mesh.
from measure_rear_clearance76 import prepare,rear_depth
from cape_support75 import constrained_worlds
import copy
candidate=copy.copy(body);candidate['ids']=body['ids'].copy();candidate['weights']=body['weights'].copy();target_joints={g.nodes[n]['name']:i for i,n in enumerate(body['joints'])}
for i,j in zip(selected,mapping):
 bag={}
 for k,w in zip(original['ids'][j],original['weights'][j]):
  if w>1e-7:n=anchor(og.nodes[original['joints'][int(k)]]['name']);bag[n]=bag.get(n,0.)+float(w)
 row=sorted(bag.items(),key=lambda x:-x[1]);assert len(row)<=4;candidate['ids'][i]=0;candidate['weights'][i]=0
 for k,(n,w) in enumerate(row):candidate['ids'][i,k]=target_joints[n];candidate['weights'][i,k]=w
_,_,cape,bodyfaces,regions,_=prepare(77);paint_test=[]
for clip,time in [('weapon_stand_idle',0),('weapon_run_s',5/30),('weapon_run_n',5/30),('weapon_crouch_idle',0),('ability_stand_cast',10/30),('melee_quick_1',7/30)]:
 world=constrained_worlds(g,clip,time);alignment=frame@g.rest[g.names['spine_3']]@np.linalg.inv(world[g.names['spine_3']]);cc=(alignment@np.c_[g.pose(cape,world),np.ones(len(cape['positions']))].T).T[:,:3];cf=np.r_[*[cape['faces'][ix] for ix in regions.values()]];points=np.r_[cc[np.unique(cf)],cc[cf].mean(1)];points=points[(points[:,2]>.65)&(points[:,2]<.89)&(abs(points[:,1])<.205)]
 row={'clip':clip}
 for label,part in [('current',body),('original_weights',candidate)]:
  pp=(alignment@np.c_[g.pose(part,world),np.ones(len(part['positions']))].T).T[:,:3];depth=rear_depth(pp[bodyfaces],points);hit=np.isfinite(depth);gap=depth[hit]-points[hit,0];row[label]={'penetrating_samples':int((gap<0).sum()),'maximum_depth_cm':float(max(0,-gap.min())*100)}
 paint_test.append(row)
report={'build':77,'region':'rear torso nativeZ65-89cm, lateral+-20.5cm, spine/pelvis skin>80%','upper_back_vertices':len(selected),'upper_back_triangles':len(faces),'degenerate_triangles':int((area<1e-10).sum()),'duplicate_coincident_triangles':sum(n-1 for n in keys.values() if n>1),'original_to_rem_fit_comparison':{'method':'original Persona rest mesh mapped by UV, fitted through original per-bone anatomical segment rule','rms_cm':float(np.sqrt(np.mean(np.sum(diff**2,axis=1)))),'current_minus_original_fit_nativeXYZ_mean_cm':diff.mean(0).tolist(),'depth_difference_cm_p05_p50_p95':np.quantile(diff[:,0],[.05,.5,.95]).tolist(),'skin_weight_L1_difference_p50_p95':np.quantile(paint,[.5,.95]).tolist()},'source77_vs46_upper_back_position_change_cm_p50_p95_max':np.quantile(history,[.5,.95,1]).tolist(),'source_vertex_ids':sourceids.tolist(),'compiled_vertex_ids':selected.tolist(),'original_paint_test':paint_test,'native_game_physics_simulated':False};(ROOT/'reports/upper_back78_analysis.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if not k.endswith('vertex_ids')},indent=2))
