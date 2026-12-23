"""Inset only the rear shirt, preserving cape, guard, UV and skeletal definitions."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from v23_native import dm,transform
from back_pocket78 import deform,weight,smooth
old=json.loads((ROOT/'config/runtime_v77_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.78-upper-back-shirt-pocket',base='staging/v77_compiled',payload='staging/v78_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_shirt78'),game=str(sdk/'game/citadel_addons/invoker_rem_shirt78'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True);d=dm.load(str(source/old['hero_dmx']));mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Body');dag=next(e for e in d.elements if e.type=='DmeDag' and e.get('shape')==mesh);matrix=transform(dag['transform']);inverse=np.linalg.inv(matrix);model=next(e for e in d.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];depth=.07
state=mesh['currentState'];pi=np.array(state['position$0Indices']);ni=np.array(state['normal$0Indices']);allowed=set();triangles=[]
for fs in mesh['faceSets']:
 face=[]
 for corner in fs['faces']:
  if corner>=0:face.append(int(corner));continue
  if face:
   if fs['material']['mtlName'].removesuffix('.vmat').endswith('/invoker_kid_body'):allowed.update(pi[face].tolist())
   for i in range(1,len(face)-1):triangles.append([face[0],face[i],face[i+1]])
  face=[]
triangles=np.array(triangles);seen=set();affected=[];normal_ids=[]
for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
 if id(state) in seen:continue
 seen.add(id(state));before=np.array(state['position$0']);native=(matrix@np.c_[before,np.ones(len(before))].T).T[:,:3]*.0254;ids=np.array(state['blendindices$0']).reshape(-1,int(state['jointCount']));weights=np.array(state['blendweights$0']).reshape(ids.shape);support=np.array([sum(float(w) for j,w in zip(row,ws) if names[int(j)] in ('pelvis','spine_0','spine_1','spine_2','spine_3','neck_0')) for row,ws in zip(ids,weights)]);candidate=deform(native,depth,support);active=np.array([i in allowed for i in range(len(before))]);candidate[~active]=native[~active];changed=np.flatnonzero(np.linalg.norm(candidate-native,axis=1)>1e-9);after=before.copy();after[changed]=(inverse@np.c_[candidate[changed]/.0254,np.ones(len(changed))].T).T[:,:3];state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in after],dm.Vector3)
 # Weld equal authored corner normals at each position before updating smoothing.
 oldtri,newtri=before[pi[triangles]],after[pi[triangles]];oldcross=np.cross(oldtri[:,1]-oldtri[:,0],oldtri[:,2]-oldtri[:,0]);newcross=np.cross(newtri[:,1]-newtri[:,0],newtri[:,2]-newtri[:,0]);normals=np.array(state['normal$0']);groups={};members={};normalgroup=np.full(len(normals),-1,int)
 for fs in mesh['faceSets']:
  for corner in fs['faces']:
   if corner<0:continue
   n=int(ni[corner]);key=(fs['material']['mtlName'],*np.round(before[pi[corner]],5),*np.round(normals[n],5))
   if key not in groups:groups[key]=len(groups)
   group=groups[key];normalgroup[n]=group;members.setdefault(group,set()).add(n)
 oldacc=np.zeros((len(groups),3));newacc=np.zeros_like(oldacc)
 for corner in range(3):np.add.at(oldacc,normalgroup[ni[triangles[:,corner]]],oldcross);np.add.at(newacc,normalgroup[ni[triangles[:,corner]]],newcross)
 changedtri=np.isin(pi[triangles],changed).any(1);affected_groups=np.unique(normalgroup[ni[triangles[changedtri]]]);rotations={};affected_normals=[]
 for group in affected_groups:
  a,b=oldacc[group],newacc[group]
  if np.linalg.norm(a)<1e-10 or np.linalg.norm(b)<1e-10:continue
  a/=np.linalg.norm(a);b/=np.linalg.norm(b)
  if np.linalg.norm(a-b)<1e-10:continue
  rotation=Rotation.align_vectors([b],[a])[0].as_matrix()
  for n in members[group]:
   normals[n]=rotation@normals[n];normals[n]/=np.linalg.norm(normals[n]);rotations[n]=rotation;affected_normals.append(n)
 state['normal$0']=dm.make_array([dm.Vector3(v.tolist()) for v in normals],dm.Vector3)
 if not affected:affected=changed.tolist();normal_ids=list(map(int,affected_normals));base_native=native;final_native=candidate;normal_rotations=rotations
# Preserve facial morphs exactly; never silently carve expression targets.
morph_hits={}
for delta in mesh['deltaStates']:
 hits=set(delta.get('position$0Indices',[]))&set(affected)
 normalhits=set(delta.get('normal$0Indices',[]))&set(normal_rotations)
 if hits or normalhits:morph_hits[delta.name]={'positions':len(hits),'normals':len(normalhits)}
assert not morph_hits,morph_hits
d.write(str(content/p['hero_dmx']),'binary',9);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v78_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build78';out.mkdir(exist_ok=True);(out/'authoring.json').write_text(json.dumps({'base_build':77,'changed_mesh':'Invoker_Body','maximum_inward_recess_cm':7,'source_vertex_ids':affected,'normal_ids':normal_ids,'body_mesh_to_model':matrix.tolist(),'actual_displacement_cm_p50_p95_max':np.quantile(np.linalg.norm(final_native-base_native,axis=1)[affected]*100,[.5,.95,1]).tolist(),'source_region_bounds_native_cm':[(base_native[affected].min(0)*100).tolist(),(base_native[affected].max(0)*100).tolist()],'morphs_untouched':True,'cape_guards_weights_topology_uv_unchanged':True,'original_analysis':'reports/upper_back78_analysis.json','native_game_tested':False},indent=2));print('AUTHORED78',len(affected),'shirt vertices;max7cm recess;allmorphs retained')
