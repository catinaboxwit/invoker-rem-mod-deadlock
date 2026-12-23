"""Restore natural rear-shirt motion and let the rear belt follow its surface."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import trimesh
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy
from cloth_pose46 import Gltf
from garment_surface49 import ray_hits
old=json.loads((ROOT/'config/runtime_v56_plan.json').read_text());original=json.loads((ROOT/'config/runtime_v46_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13';p=copy.deepcopy(old);p.update(version='0.1.0-runtime-test.57-rear-shirt-belt-follow',base='staging/v56_compiled',payload='staging/v57_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_backshirt57'),game=str(sdk/'game/citadel_addons/invoker_rem_backshirt57'),hero_dmx='models/invoker_rem/backshirt57/body_rear_release.dmx',belt_dmx='models/invoker_rem/backshirt57/belt_rear_follow.dmx',compile_sources=[old['hero_model']]);src=Path(old['content']);out=Path(p['content']);out.mkdir(parents=True,exist_ok=True);text=(src/old['hero_model']).read_text();doc=parse_kv3(text)
for n in walk(doc):
 for value in n.values():
  if isinstance(value,str) and len(value)<240 and (src/value).is_file():
   f=out/value;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/value,f)
d=dm.load(str(src/old['hero_dmx']));r=dm.load(str(Path(original['content'])/original['hero_dmx']));belt=dm.load(str(src/old['belt_dmx']));d.allow_random_ids=True;belt.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');rm=next(e for e in r.elements if e.type=='DmeModel');bm=next(e for e in belt.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];rn=[j.name for j in rm['jointList']];lookup={n:i for i,n in enumerate(names)};body=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Body');ref=next(e for e in r.elements if e.type=='DmeMesh' and e.name=='Invoker_Body');v=body['currentState'];rv=ref['currentState'];rawtog=lambda pts:np.asarray(pts)[:,[0,2,1]]*np.array([1,1,-1])*.0254;gtoraw=lambda pts:np.asarray(pts)[:,[0,2,1]]*np.array([1,-1,1])/.0254;gp=rawtog(v['position$0']);rp=rawtog(rv['position$0']);ids=np.array(v['blendindices$0']).reshape(-1,4);weights=np.array(v['blendweights$0']).reshape(-1,4);ri=np.array(rv['blendindices$0']).reshape(-1,4);rw=np.array(rv['blendweights$0']).reshape(-1,4);g=Gltf(ROOT/'assets/compiled_review/v56_garments.gltf');part=g.primitives[0];world=g.worlds('weapon_stand_idle',0);table={g.nodes[j]['name']:i for i,j in enumerate(part['joints'])}
def matrix(row):return sum(w*(world[part['joints'][table[n]]]@part['bind'][table[n]]) for n,w in row.items())
def row_at(i):return {names[int(j)]:float(w) for j,w in zip(ids[i],weights[i]) if w>1e-7}
changed=[];normalmap={};errors=[];samples=[]
for i in range(len(gp)):
 a=row_at(i);b={rn[int(j)]:float(w) for j,w in zip(ri[i],rw[i]) if w>1e-7}
 if rp[i,2]>=-.03 or sum(abs(a.get(n,0)-b.get(n,0)) for n in set(a)|set(b))<1e-4:continue
 amount=float(np.clip((-.03-rp[i,2])/.05,0,1));amount=amount*amount*(3-2*amount);oldmat=matrix(a);target=(oldmat@np.r_[gp[i],1])[:3];new={n:(1-amount)*a.get(n,0)+amount*b.get(n,0) for n in set(a)|set(b)};row=sorted(((n,w) for n,w in new.items() if w>1e-7),key=lambda x:-x[1])[:4];total=sum(w for n,w in row);new={n:w/total for n,w in row};mat=matrix(new);gp[i]=(np.linalg.inv(mat)@np.r_[target,1])[:3];ids[i]=[lookup[n] for n in new]+[0]*(4-len(new));weights[i]=list(new.values())+[0.]*(4-len(new));normalmap[i]=np.linalg.inv(mat[:3,:3])@oldmat[:3,:3];errors.append(float(np.linalg.norm((mat@np.r_[gp[i],1])[:3]-target)));changed.append(i);samples.append({'id':i,'rear_blend':amount})
def update_normals(v,normalmap):
 ni=np.array(v['normal$0Indices']);pi=np.array(v['position$0Indices']);normals=np.array(v['normal$0']);oldnormals=normals.copy()
 for corner,pid in enumerate(pi):
  if int(pid) not in normalmap:continue
  normal=oldnormals[ni[corner]][[0,2,1]]*np.array([1,1,-1]);normal=normalmap[int(pid)]@normal;normal/=np.linalg.norm(normal);normals[ni[corner]]=normal[[0,2,1]]*np.array([1,-1,1])
 v['normal$0']=dm.make_array([dm.Vector3(q.tolist()) for q in normals],dm.Vector3)
v['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in gtoraw(gp)],dm.Vector3);v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(weights.flatten().tolist(),float);update_normals(v,normalmap)
# Only the actual shirt is a fitting surface (exclude the hands at belt height).
rg=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');rpart=rg.primitives[0];clothids=json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text())[0]['ids'];clothmask=cKDTree(rpart['positions'][clothids]).query(rp)[0]<2e-5;pi=np.array(v['position$0Indices']);faces=pi[np.array(body['faceSets'][0]['faces']).reshape(-1,4)[:,:3]];faces=faces[clothmask[faces].all(1)];posed=np.array([(matrix(row_at(i))@np.r_[pt,1])[:3] for i,pt in enumerate(gp)]);triangles=posed[faces];proxy=trimesh.Trimesh(posed,faces,process=False)
mainj,parents=hierarchy(model);bj,_=hierarchy(bm);added=[]
def ensure_bone(name):
 if name in bj:return
 parent=parents[name]
 if parent:ensure_bone(parent)
 source=mainj[name]['transform'];t=belt.add_element(name,'DmeTransform');t['position']=dm.Vector3(list(source['position']));t['orientation']=dm.Quaternion(list(source['orientation']));j=belt.add_element(name,'DmeJoint');j['transform']=t;j['children']=dm.make_array([],dm.Element);(bj[parent] if parent else bm)['children'].append(j);bm['jointList'].append(j);bj[name]=j;added.append(name)
 for state in bm['baseStates']:
  source=next(t for t in model['baseStates'][0]['transforms'] if t.name==name);bt=belt.add_element(name,'DmeTransform');bt['position']=dm.Vector3(list(source['position']));bt['orientation']=dm.Quaternion(list(source['orientation']));state['transforms'].append(bt)
leather=next(e for e in belt.elements if e.type=='DmeMesh' and e.name=='Leather_Belt50');lv=leather['currentState'];lp=rawtog(lv['position$0']);lnames=[j.name for j in bm['jointList']];li=np.array(lv['blendindices$0']).reshape(-1,4);lw=np.array(lv['blendweights$0']).reshape(-1,4);oldrows=[{lnames[int(j)]:float(w) for j,w in zip(ii,ww) if w>1e-7} for ii,ww in zip(li,lw)];targets=np.array([(matrix(row)@np.r_[pt,1])[:3] for row,pt in zip(oldrows,lp)]);cx=float(np.mean(targets[:,0]));cz=float(np.mean(targets[:,2]));origins=targets.copy();origins[:,0]=cx;origins[:,2]=cz;directions=targets-origins;directions/=np.linalg.norm(directions,axis=1)[:,None];hits=ray_hits(targets,origins,directions,triangles);closest,_,tid=trimesh.proximity.closest_point_naive(proxy,targets);newrows=[];beltchanges=[];bnormal={}
for i,(point,oldrow) in enumerate(zip(targets,oldrows)):
 hit,face,bary=hits[i]
 if hit is None:face=int(tid[i]);bary=trimesh.triangles.points_to_barycentric(triangles[[face]],closest[[i]])[0]
 if not any(int(vi) in set(changed) and amount>1e-6 for vi,amount in zip(faces[face],bary)):newrows.append(oldrow);continue
 sampled={}
 for vi,amount in zip(faces[face],bary):
  for n,w in row_at(vi).items():sampled[n]=sampled.get(n,0.)+float(w*amount)
 row=sorted(((n,w) for n,w in sampled.items() if w>1e-7),key=lambda q:-q[1])[:4];total=sum(w for n,w in row);new={n:w/total for n,w in row};newrows.append(new);mat=matrix(new);point=point+directions[i]*.004;lp[i]=(np.linalg.inv(mat)@np.r_[point,1])[:3];bnormal[i]=np.linalg.inv(mat[:3,:3])@matrix(oldrow)[:3,:3];beltchanges.append(i)
for row in newrows:
 for name in row:ensure_bone(name)
lnames=[j.name for j in bm['jointList']];lidx={n:i for i,n in enumerate(lnames)}
for i,row in enumerate(newrows):li[i]=[lidx[n] for n in row]+[0]*(4-len(row));lw[i]=list(row.values())+[0.]*(4-len(row))
lv['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in gtoraw(lp)],dm.Vector3);lv['blendindices$0']=dm.make_array(li.flatten().tolist(),int);lv['blendweights$0']=dm.make_array(lw.flatten().tolist(),float);update_normals(lv,bnormal)
for path in (p['hero_dmx'],p['belt_dmx']):(out/path).parent.mkdir(parents=True,exist_ok=True)
d.write(str(out/p['hero_dmx']),'binary',9);belt.write(str(out/p['belt_dmx']),'binary',9);render=next(n for n in doc['rootNode']['children'] if n['_class']=='RenderMeshList')['children'];next(n for n in render if n.get('filename')==old['hero_dmx'])['filename']=p['hero_dmx'];next(n for n in render if n.get('filename')==old['belt_dmx'])['filename']=p['belt_dmx'];raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(out/p['hero_model']).write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v57_plan.json').write_text(json.dumps(p,indent=2));report={'rear_source_positions':changed,'release_samples':samples,'rear_blend_fade_depth_m':.05,'shirt_skin_reference':46,'standing_pose_max_error_m':max(errors),'rear_belt_positions':beltchanges,'belt_added_existing_body_bones':added,'front_buckle_and_hanging_ends_unchanged':True,'cape_and_all_physics_unchanged':True};(ROOT/'config/v57_rear_shirt.json').write_text(json.dumps(report,indent=2));print('AUTHORED57 coordinated rear shirt/belt',len(changed),len(beltchanges),'added existing palette bones',added)
