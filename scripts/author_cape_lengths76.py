"""Move the complete rear assembly and matching cages outward without stretching."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds,euler
from scipy.spatial.transform import Rotation
old=json.loads((ROOT/'config/runtime_v75_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.76-rear-shirt-clearance',base='staging/v75_compiled',payload='staging/v76_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_clearance76'),game=str(sdk/'game/citadel_addons/invoker_rem_clearance76'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True);search=json.loads((ROOT/'reports/rear_clearance76_hinge_search.json').read_text());pivot=np.array(search['pivot_native_m'])/.0254;rotation=Rotation.from_euler('y',15,degrees=True).as_matrix();delta=np.array([-.04/.0254,0.,0.]);transform=np.eye(4);transform[:3,:3]=rotation;transform[:3,3]=pivot+delta-rotation@pivot;parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts'];d=dm.load(str(source/old['hero_dmx']));meshes={e.name:e for e in d.elements if e.type=='DmeMesh'}
def move(mesh,ids):
 seen=set()
 for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
  if id(state) in seen:continue
  seen.add(id(state));pts=np.array(state['position$0']);pts[ids]=(transform@np.c_[pts[ids],np.ones(len(ids))].T).T[:,:3];state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in pts],dm.Vector3)
  selected=set(ids);pi=np.array(state['position$0Indices']);ni=np.array(state['normal$0Indices']);normals=np.array(state['normal$0']);out=[dm.Vector3((rotation@normals[n] if int(i) in selected else normals[n]).tolist()) for i,n in zip(pi,ni)];state['normal$0']=dm.make_array(out,dm.Vector3);state['normal$0Indices']=dm.make_array(list(range(len(out))),int)
selected={}
for name,label,components in [('PersonaCape60_Main','dota_cape',[1,2]),('DetachedShort72','dota_cape',[0]),('PersonaCape60_CollarBowTie','dota_shoulder',[4,8,9])]:
 ids=[i for c in parts[label]['components'] if c['component'] in components for i in c['ids']];move(meshes[name],ids);selected[name]=ids
d.write(str(content/p['hero_dmx']),'binary',9)
for group in (0,4):
 rel=f'models/invoker_rem/personacape60/proxy_{group}.dmx';q=dm.load(str(source/rel));m=next(e for e in q.elements if e.type=='DmeMesh');move(m,list(range(len(m['currentState']['position$0']))));q.write(str(content/rel),'binary',9)
model=next(e for e in d.elements if e.type=='DmeModel');j,parents=hierarchy(model);world=worlds(j,parents);path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text);guards=[]
for n in walk(doc):
 if n.get('_class')=='ClothShapeBox' and n.get('name','').startswith('inner64_barrier_'):
  pitch,yaw,roll=n['angles'];local=np.eye(4);local[:3,:3]=Rotation.from_euler('ZYX',[yaw,pitch,roll],degrees=True).as_matrix();local[:3,3]=n['origin'];local=np.linalg.inv(world[n['parent_bone']])@transform@world[n['parent_bone']]@local;n['origin']=local[:3,3].tolist();n['angles']=euler(Rotation.from_matrix(local[:3,:3]).as_quat());guards.append(n['name'])
assert len(guards)==6;path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n');shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v76_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build76';out.mkdir(exist_ok=True);(out/'authoring.json').write_text(json.dumps({'base_build':75,'outward_top_cm':4,'outward_pitch_deg':15,'source_transform':transform.tolist(),'source_delta':delta.tolist(),'selected':selected,'proxy_groups':[0,4],'translated_guards':guards,'rigid_transform_without_scaling_or_weight_changes':True,'baseline_measurement':'reports/rear_clearance75.json','native_game_tested':False},indent=2));print('AUTHORED76 rear assembly hinged15deg outward, top4cm outward')
