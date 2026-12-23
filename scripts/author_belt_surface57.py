"""Bind the rear leather exactly to sampled skinned-shirt triangles.

No cape controls or physics change. Weighted parent targets reproduce the
shirt's actual linear skinning instead of approximating a new bone field.
"""
import json,copy,re
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3,serialize
from v23_native import dm,hierarchy,euler
from cloth_pose46 import Gltf
from garment_frames47 import bind_world,native_pose_bank
from garment_surface49 import ray_hits
import trimesh
p=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v56_plan.json').read_text());content=Path(p['content']);text=(content/p['hero_model']).read_text();doc=parse_kv3(text);g=Gltf(ROOT/'assets/compiled_review/v57_garments.gltf');body=g.primitives[0];sk=json.loads((ROOT/'reports/v57_model.json').read_text())['m_modelSkeleton'];names=sk['m_boneName'];rest=bind_world(sk);world=g.worlds('weapon_stand_idle',0);native=native_pose_bank(g,sk,world);root=names.index('root_motion');A=rest[root]@np.linalg.inv(g.rest[g.names['root_motion']]);sp0=names.index('spine_0');ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');refbody=ref.primitives[0];components=json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text());from surface_match47 import match
mapping=match(refbody,body);mask=np.zeros(len(body['positions']),bool);mask[mapping[components[0]['ids']]]=True;faces=body['faces'][mask[body['faces']].all(1)];points=g.pose(body,world);triangles=points[faces];proxy=trimesh.Trimesh(points,faces,process=False);d=dm.load(str(Path(old['content'])/old['belt_dmx']));d.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');joints,_=hierarchy(model);bn=[j.name for j in model['jointList']];leather=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Leather_Belt50');v=leather['currentState'];raw=np.array(v['position$0']);gp=raw[:,[0,2,1]]*np.array([1,1,-1])*.0254;ids=np.array(v['blendindices$0']).reshape(-1,4);ws=np.array(v['blendweights$0']).reshape(-1,4);table={g.nodes[j]['name']:i for i,j in enumerate(body['joints'])}
def matrix(row):return sum(w*(world[body['joints'][table[n]]]@body['bind'][table[n]]) for n,w in row.items())
oldrows=[{bn[int(j)]:float(w) for j,w in zip(ii,ww) if w>1e-7} for ii,ww in zip(ids,ws)];targets=np.array([(matrix(row)@np.r_[pt,1])[:3] for row,pt in zip(oldrows,gp)]);N=len(gp)//2;assert N==128;mid=(targets[:N]+targets[N:])*.5;center=mid.mean(0);origins=mid.copy();origins[:,0]=center[0];origins[:,2]=center[2];dirs=mid-origins;dirs/=np.linalg.norm(dirs,axis=1)[:,None];hits=ray_hits(mid,origins,dirs,triangles);closest,dist,tid=trimesh.proximity.closest_point_naive(proxy,mid);refw=world;current56=Gltf(ROOT/'assets/compiled_review/v56_garments.gltf');oldbody=current56.primitives[0];old_to_new=match(oldbody,body);inverse=np.empty(len(old_to_new),int);inverse[old_to_new]=np.arange(len(old_to_new));sourcechanged=set(json.loads((ROOT/'config/v57_rear_shirt.json').read_text())['rear_source_positions']);# Find changed compiled points from their actual weights/positions, not an atlas guess.
boneids0=np.array([[current56.nodes[oldbody['joints'][int(j)]]['name'] for j in row] for row in oldbody['ids']]);boneids1=np.array([[g.nodes[body['joints'][int(j)]]['name'] for j in row] for row in body['ids']]);changed=np.zeros(len(body['positions']),bool)
for i in body['used']:
 oi=inverse[i];a={n:float(w) for n,w in zip(boneids0[oi],oldbody['weights'][oi]) if w>1e-6};b={n:float(w) for n,w in zip(boneids1[i],body['weights'][i]) if w>1e-6};changed[i]=sum(abs(a.get(n,0)-b.get(n,0)) for n in set(a)|set(b))>1e-4
constraints=[];helpers=[];normalmap={};modified=[];helperbinds={};refmats={};inputrows={}
for k in range(N):
 hit,fi,bary=hits[k]
 if hit is None:fi=int(tid[k]);bary=trimesh.triangles.points_to_barycentric(triangles[[fi]],closest[[k]])[0]
 if not any(changed[int(vi)] and w>1e-6 for vi,w in zip(faces[fi],bary)):continue
 # Expand barycentric surface binding into exact per-bone skinning offsets.
 weights={};offsets={}
 for vi,bc in zip(faces[fi],bary):
  for ji,weight in zip(body['ids'][vi],body['weights'][vi]):
   weight=float(weight*bc)
   if weight<=1e-8:continue
   name=g.nodes[body['joints'][int(ji)]]['name'];index=names.index(name);local= np.linalg.inv(rest[index])@A@g.rest[g.names[name]]@body['bind'][int(ji)]@np.r_[body['positions'][vi],1];weights[name]=weights.get(name,0.)+weight;offsets[name]=offsets.get(name,np.zeros(3))+weight*local[:3]
 total=sum(weights.values());weights={n:w/total for n,w in weights.items()};offsets={n:offsets[n]/(weights[n]*total) for n in weights};surface=sum(w*(native[names.index(n)]@np.r_[offsets[n],1])[:3] for n,w in weights.items());desired=(A@np.r_[mid[k]+dirs[k]*.002,1])[:3];delta=desired-surface;refrot=native[sp0,:3,:3];helper=f'iv_belt_surface57_{k:03d}';hb=np.eye(4);hb[:3,:3]=rest[sp0,:3,:3];hb[:3,3]=desired;local=np.linalg.inv(rest[sp0])@hb;tr=d.add_element(helper,'DmeTransform');tr['position']=dm.Vector3((local[:3,3]/.0254).tolist());tr['orientation']=dm.Quaternion(R.from_matrix(local[:3,:3]).as_quat().tolist());joint=d.add_element(helper,'DmeJoint');joint['transform']=tr;joint['children']=dm.make_array([],dm.Element);joints['spine_0']['children'].append(joint);model['jointList'].append(joint);hidx=len(model['jointList'])-1
 for state in model['baseStates']:
  t=d.add_element(helper,'DmeTransform');t['position']=dm.Vector3(list(tr['position']));t['orientation']=dm.Quaternion(list(tr['orientation']));state['transforms'].append(t)
 children=[{'_class':'AnimConstraintSlave','parent_bone':helper,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]}];definition=[]
 for n,w in weights.items():
  i=names.index(n);offset=offsets[n]+np.linalg.inv(native[i,:3,:3])@delta;q=R.from_matrix(np.linalg.inv(native[i,:3,:3])@refrot).as_quat();children.append({'_class':'AnimConstraintBoneInput','parent_bone':n,'weight':w,'relative_origin':(offset/.0254).tolist(),'relative_angles':euler(q)});definition.append({'bone':n,'weight':w,'offset_m':offset.tolist(),'rotation_xyzw':q.tolist()})
 constraints.append({'_class':'AnimConstraintParent','name':'belt_surface_follow57_'+str(k),'children':children});hr=np.eye(4);hr[:3,:3]=refrot;hr[:3,3]=desired;helperbinds[helper]=hb.tolist();refmats[helper]=hr.tolist();inputrows[helper]=definition
 for vi in (k,k+N):
  oldmat=matrix(oldrows[vi]);target=(A@np.r_[targets[vi]+dirs[k]*.002,1]);nativepoint=hb@np.linalg.inv(hr)@target;gp[vi]=(np.linalg.inv(A)@nativepoint)[:3];ids[vi]=[hidx,0,0,0];ws[vi]=[1.,0.,0.,0.];normalmap[vi]=np.linalg.inv(A[:3,:3])@hb[:3,:3]@np.linalg.inv(hr[:3,:3])@A[:3,:3]@oldmat[:3,:3];modified.append(vi)
 helpers.append(helper)
v['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in gp[:,[0,2,1]]*np.array([1,-1,1])/.0254],dm.Vector3);v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(ws.flatten().tolist(),float);pi=np.array(v['position$0Indices']);ni=np.array(v['normal$0Indices']);norm=np.array(v['normal$0']);oldnorm=norm.copy()
for corner,vi in enumerate(pi):
 if int(vi) not in normalmap:continue
 n=normalmap[int(vi)]@(oldnorm[ni[corner]][[0,2,1]]*np.array([1,1,-1]));n/=np.linalg.norm(n);norm[ni[corner]]=n[[0,2,1]]*np.array([1,-1,1])
v['normal$0']=dm.make_array([dm.Vector3(q.tolist()) for q in norm],dm.Vector3);d.write(str(content/p['belt_dmx']),'binary',9);cs=next(n for n in doc['rootNode']['children'] if n['_class']=='AnimConstraintList')['children'];cs[:]=[c for c in cs if not c.get('name','').startswith('belt_surface_follow57_')];cs.extend(constraints);rawtext=text.splitlines()[0]+'\n'+serialize(doc)+'\n';rawtext=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',rawtext);(content/p['hero_model']).write_text(rawtext);report={'helpers':helpers,'definitions':inputrows,'bind_world_native_m':helperbinds,'reference_world_native_m':refmats,'rear_belt_positions':modified,'additional_rear_clearance_m':.002,'source_model_node_count':len(model['jointList']),'source_shirt_surface_version':'compiled57 coordinated shirt'};(ROOT/'config/v57_belt_surface.json').write_text(json.dumps(report,indent=2));cfg=json.loads((ROOT/'config/v57_rear_shirt.json').read_text());cfg['rear_belt_positions']=modified;cfg['belt_surface_helpers']=helpers;cfg['belt_added_existing_body_bones']=[];(ROOT/'config/v57_rear_shirt.json').write_text(json.dumps(cfg,indent=2));print('AUTHORED EXACT BELT SURFACE',len(helpers),'helpers;',len(modified),'paired leather points')
