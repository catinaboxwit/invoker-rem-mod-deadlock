"""Make the visible short strands rigid to the torso; preserve all other assets."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from v23_native import dm
old=json.loads((ROOT/'config/runtime_v83_plan.json').read_text());p=copy.deepcopy(old);p.pop('compiled_physics_patch',None);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.86-rigid-short-strands',base='staging/v83_compiled',payload='staging/v86_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_rigid86'),game=str(sdk/'game/citadel_addons/invoker_rem_rigid86'));source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True);d=dm.load(str(source/p['hero_dmx']));model=next(e for e in d.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];spine=names.index('spine_3');mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='DetachedShort72');ids=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'][0]['ids'];seen=set()
for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
 if id(state) in seen:continue
 seen.add(id(state));bi=np.array(state['blendindices$0']).reshape(-1,int(state['jointCount']));bw=np.array(state['blendweights$0']).reshape(bi.shape);bi[ids]=0;bw[ids]=0;bi[ids,0]=spine;bw[ids,0]=1.;state['blendindices$0']=dm.make_array(bi.flatten().tolist(),int);state['blendweights$0']=dm.make_array(bw.flatten().tolist(),float)
d.write(str(content/p['hero_dmx']),'binary',9);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v86_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build86';out.mkdir(exist_ok=True);(out/'authoring.json').write_text(json.dumps({'base_build':83,'mesh':'DetachedShort72','selected_source_ids':ids,'new_only_driver':'spine_3','source_positions_normals_uvs_topology_unchanged':True,'short_cloth_motion_intentionally_removed':True,'long_physics_unchanged':True,'native_game_tested':False},indent=2));print('AUTHORED86 all372 short vertices rigid spine3; no geometry or physics-source edits')
