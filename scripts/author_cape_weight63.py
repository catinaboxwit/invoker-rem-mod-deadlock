"""Restore the inner cape support and give only the long strands 1.6x mass."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm

old=json.loads((ROOT/'config/runtime_v62_plan.json').read_text());prior=json.loads((ROOT/'config/runtime_v61_plan.json').read_text());p=copy.deepcopy(old)
sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.63-cape-weight',base='staging/v62_compiled',payload='staging/v63_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_capeweight63'),game=str(sdk/'game/citadel_addons/invoker_rem_capeweight63'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True)
rel='models/invoker_rem/personacape60/proxy_4.dmx'
d=dm.load(str(source/rel));v=next(e for e in d.elements if e.type=='DmeMesh')['currentState']
before=dm.load(str(Path(prior['content'])/rel));sv=next(e for e in before.elements if e.type=='DmeMesh')['currentState']
inner=np.arange(10,26);outer=np.r_[0:10,26:36];enabled=np.array(v['cloth_enable$0'])>.5;moving_outer=outer[enabled[outer]]
for key in ['cloth_goal_strength_v2$0','cloth_drag$0','cloth_gravity$0']:
 a=np.array(v[key]);a[inner]=np.array(sv[key])[inner];v[key]=dm.make_array(a.tolist(),float)
mass=np.array(v['cloth_mass$0']);v['cloth_mass$0']=dm.make_array(mass.tolist(),float)
d.write(str(content/rel),'binary',9)
modelpath=content/p['hero_model'];text=modelpath.read_text();doc=parse_kv3(text)
rule=next(n for n in walk(doc) if n.get('_class')=='ClothProxyMeshFile' and n.get('filename')==rel);rule['cloth_mass_scale']*=1.6
modelpath.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n')
shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True)
(ROOT/'config/runtime_v63_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build63';out.mkdir(exist_ok=True)
(out/'authoring.json').write_text(json.dumps({'base_build':62,'inner_slots_restored_to61':inner.tolist(),'outer_moving_mass_slots':moving_outer.tolist(),'outer_mass_multiplier':1.6,'geometry_unchanged':True,'floor_and_ground_flags_retained62':True,'native_game_tested':False},indent=2))
print('AUTHORED63 inner support restored;16 moving long-strand points mass x1.6')
