"""Undo70 and rigidly relocate the complete short cape, including attachment points."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds

old=json.loads((ROOT/'config/runtime_v69_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.71-short-cape-relocate',base='staging/v69_compiled',payload='staging/v71_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_caperelocate71'),game=str(sdk/'game/citadel_addons/invoker_rem_caperelocate71'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True)
d=dm.load(str(source/old['hero_dmx']));model=next(e for e in d.elements if e.type=='DmeModel');joints,parents=hierarchy(model);world=worlds(joints,parents)
mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='PersonaCape60_Main');parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];selected=np.array(parts[0]['ids']);delta=np.array([-.08/.0254,0.,0.])

def move(mesh,indices):
 seen=set()
 for v in [mesh['currentState'],*mesh.get('baseStates',[])]:
  if id(v) in seen:continue
  seen.add(id(v));pos=np.array(v['position$0']);pos[indices]+=delta;v['position$0']=dm.make_array([dm.Vector3(x.tolist()) for x in pos],dm.Vector3)

move(mesh,selected);d.write(str(content/p['hero_dmx']),'binary',9)
rel='models/invoker_rem/personacape60/proxy_4.dmx';q=dm.load(str(source/rel));move(next(e for e in q.elements if e.type=='DmeMesh'),np.arange(10,26));q.write(str(content/rel),'binary',9)
path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text);moved=[]
for n in walk(doc):
 if n.get('_class')=='ClothShapeBox' and n.get('name','').startswith('inner64_barrier_'):
  local_delta=np.linalg.inv(world[n['parent_bone']])[:3,:3]@delta;n['origin']=(np.array(n['origin'])+local_delta).tolist();moved.append(n['name'])
assert len(moved)==6
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n')
shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True)
(ROOT/'config/runtime_v71_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build71';out.mkdir(exist_ok=True)
(out/'authoring.json').write_text(json.dumps({'base_build':69,'reverts_build70':True,'short_rigid_translation_m':[-.08,0,0],'short_vertices':len(selected),'short_proxy_slots':list(range(10,26)),'relocated_fixed_slots':[10,13,18,21],'all_short_vertex_weights_unchanged':True,'long_geometry_exact69':True,'no_weighted_partial_translation':True,'six_barriers_translated':moved,'physics_pins_relocated_not_disabled':True,'native_game_tested':False},indent=2))
print('AUTHORED71: whole short cape and all16 proxy points translated8cm; long cape reverted69')
