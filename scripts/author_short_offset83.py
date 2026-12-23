"""Rigid five-millimetre short-mesh inset; retain every physics source asset."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from v23_native import dm
old=json.loads((ROOT/'config/runtime_v82_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.pop('compiled_physics_patch',None);p.update(version='0.1.0-runtime-test.83-short-mesh-inset',base='staging/v82_compiled',payload='staging/v83_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_short83'),game=str(sdk/'game/citadel_addons/invoker_rem_short83'));source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True);d=dm.load(str(source/p['hero_dmx']));mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='DetachedShort72');ids=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'][0]['ids'];seen=set()
for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
 if id(state) in seen:continue
 seen.add(id(state));pos=np.array(state['position$0']);pos[ids,0]+=.005/.0254;state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in pos],dm.Vector3)
d.write(str(content/p['hero_dmx']),'binary',9);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v83_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/build83/authoring.json').write_text(json.dumps({'base_build':82,'mesh':'DetachedShort72','selected_source_ids':ids,'rigid_native_translation_m':[.005,0,0],'cage_and_physics_sources_unchanged':True,'normals_uvs_weights_topology_lengths_unchanged':True,'native_game_tested':False},indent=2));print('AUTHORED83 short mesh +5mm nativeX; physics source untouched')
