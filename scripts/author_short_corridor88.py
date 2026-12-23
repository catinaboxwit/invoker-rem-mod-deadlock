"""Add isolated short-layer shirt guards; preserve all existing source objects."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds,euler
from fit_short_body88 import fit

old=json.loads((ROOT/'config/runtime_v87_plan.json').read_text())
p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.88-short-collision-corridor',base='staging/v87_compiled',payload='staging/v88_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_corridor88'),game=str(sdk/'game/citadel_addons/invoker_rem_corridor88'),compiled_physics_patch='reports/build88/physics_patch.json')
source,content=Path(old['content']),Path(p['content'])
shutil.copytree(source,content,dirs_exist_ok=True)
d=dm.load(str(content/p['hero_dmx']));j,parents=hierarchy(next(e for e in d.elements if e.type=='DmeModel'));bind=worlds(j,parents)
path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text);cloth=next(n for n in walk(doc) if n.get('_class')=='Softbody')
assert not any(n.get('name','').startswith('short_body88_') for n in cloth['children'])
records=fit()
for i,r in enumerate(records):
    world=np.eye(4);world[:3,3]=np.array(r['center_m'])/.0254;local=np.linalg.inv(bind['spine_3'])@world
    shape={'_class':'ClothShapeBox','name':f'short_body88_{i:03d}','parent_bone':'spine_3','origin':local[:3,3].tolist(),'angles':euler(Rotation.from_matrix(local[:3,:3]).as_quat()),'dimensions':(2*np.array(r['half_size_m'])/.0254).tolist(),'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.0}
    cloth['children'].append(shape);r['source_shape']=shape
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n')
shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True)
(ROOT/'config/runtime_v88_plan.json').write_text(json.dumps(p,indent=2))
out=ROOT/'reports/build88';out.mkdir(exist_ok=True)
(out/'authoring.json').write_text(json.dumps({'base_build':87,'source_geometry_unchanged83':True,'new_short_body_boxes':records,'shirt_fit':'Exact clipped rest-pose torso triangles in 2.5 cm lateral / 4 cm height cells, with 2 mm shirt margin. Not an animated swept envelope.','all_new_guards_parent':'spine_3','native_physics_tested':False},indent=2))
print('AUTHORED88',len(records),'new short-only body boxes; source meshes and existing guards untouched')
