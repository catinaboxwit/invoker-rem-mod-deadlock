"""Release broad rear waist anchors; retain the actual belt support strip."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm
from cloth_pose46 import Gltf
old=json.loads((ROOT/'config/runtime_v56_plan.json').read_text());original=json.loads((ROOT/'config/runtime_v46_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13';p=copy.deepcopy(old);p.update(version='0.1.0-runtime-test.57-rear-shirt-release',base='staging/v56_compiled',payload='staging/v57_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_backshirt57'),game=str(sdk/'game/citadel_addons/invoker_rem_backshirt57'),hero_dmx='models/invoker_rem/backshirt57/body_rear_release.dmx',compile_sources=[old['hero_model']]);src=Path(old['content']);out=Path(p['content']);out.mkdir(parents=True,exist_ok=True);text=(src/old['hero_model']).read_text();doc=parse_kv3(text)
for n in walk(doc):
 for value in n.values():
  if isinstance(value,str) and len(value)<240 and (src/value).is_file():
   f=out/value;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/value,f)
d=dm.load(str(src/old['hero_dmx']));r=dm.load(str(Path(original['content'])/original['hero_dmx']));d.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');rm=next(e for e in r.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];rn=[j.name for j in rm['jointList']];lookup={n:i for i,n in enumerate(names)};body=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Body');ref=next(e for e in r.elements if e.type=='DmeMesh' and e.name=='Invoker_Body');v=body['currentState'];rv=ref['currentState'];pos=np.array(v['position$0']);rawtog=lambda pts:np.asarray(pts)[:,[0,2,1]]*np.array([1,1,-1])*.0254;gp=rawtog(pos);rp=rawtog(rv['position$0']);ids=np.array(v['blendindices$0']).reshape(-1,4);weights=np.array(v['blendweights$0']).reshape(-1,4);ri=np.array(rv['blendindices$0']).reshape(-1,4);rw=np.array(rv['blendweights$0']).reshape(-1,4)
g=Gltf(ROOT/'assets/compiled_review/v56_garments.gltf');part=next(p for p in g.primitives if p['material']=='invoker_kid_body');world=g.worlds('weapon_stand_idle',0);table={g.nodes[j]['name']:i for i,j in enumerate(part['joints'])};height=json.loads((ROOT/'config/v50_separate_belt.json').read_text())['reference_waist_height_m']
def matrix(row):return sum(w*(world[part['joints'][table[n]]]@part['bind'][table[n]]) for n,w in row.items())
changed=[];normalmap={};errors=[];samples=[]
for i in range(len(pos)):
 a={names[int(j)]:float(w) for j,w in zip(ids[i],weights[i]) if w>1e-7};b={rn[int(j)]:float(w) for j,w in zip(ri[i],rw[i]) if w>1e-7}
 if rp[i,2]>=-.03 or sum(abs(a.get(n,0)-b.get(n,0)) for n in set(a)|set(b))<1e-4:continue
 oldmat=matrix(a);target=(oldmat@np.r_[gp[i],1])[:3];distance=abs(float(target[1]-height));amount=float(np.clip((distance-.05)/.05,0,1))*(1. if target[1]>=height else .5)
 if amount<1e-7:continue
 new={n:(1-amount)*a.get(n,0)+amount*b.get(n,0) for n in set(a)|set(b)};row=sorted(((n,w) for n,w in new.items() if w>1e-7),key=lambda x:-x[1])[:4];total=sum(w for n,w in row);new={n:w/total for n,w in row};mat=matrix(new);gp[i]=(np.linalg.inv(mat)@np.r_[target,1])[:3];ids[i]=[lookup[n] for n in new]+[0]*(4-len(new));weights[i]=list(new.values())+[0.]*(4-len(new));normalmap[i]=np.linalg.inv(mat[:3,:3])@oldmat[:3,:3];errors.append(float(np.linalg.norm((mat@np.r_[gp[i],1])[:3]-target)));changed.append(i);samples.append({'id':i,'release':amount,'distance_from_belt_plane_m':distance})
v['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in gp[:,[0,2,1]]*np.array([1,-1,1])/.0254],dm.Vector3);v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(weights.flatten().tolist(),float);ni=np.array(v['normal$0Indices']);pi=np.array(v['position$0Indices']);normals=np.array(v['normal$0']);oldnormals=normals.copy()
for corner,pid in enumerate(pi):
 if int(pid) not in normalmap:continue
 normal=oldnormals[ni[corner]][[0,2,1]]*np.array([1,1,-1]);normal=normalmap[int(pid)]@normal;normal/=np.linalg.norm(normal);normals[ni[corner]]=normal[[0,2,1]]*np.array([1,-1,1])
v['normal$0']=dm.make_array([dm.Vector3(q.tolist()) for q in normals],dm.Vector3);(out/p['hero_dmx']).parent.mkdir(parents=True,exist_ok=True);d.write(str(out/p['hero_dmx']),'binary',9);render=next(n for n in doc['rootNode']['children'] if n['_class']=='RenderMeshList')['children'];next(n for n in render if n.get('filename')==old['hero_dmx'])['filename']=p['hero_dmx'];raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(out/p['hero_model']).write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v57_plan.json').write_text(json.dumps(p,indent=2));report={'rear_source_positions':changed,'release_samples':samples,'preserved_belt_half_width_m':.05,'gain_above_belt':1.,'gain_below_belt':.5,'release_fade_m':.05,'reference_waist_height_m':height,'shirt_skin_reference':46,'standing_pose_max_error_m':max(errors),'cape_and_all_physics_unchanged':True};(ROOT/'config/v57_rear_shirt.json').write_text(json.dumps(report,indent=2));print('AUTHORED57',len(changed),'rear shirt vertices released; max standing error',max(errors))
