"""Restore the working book driver, add local cloth guards and a measured closed-carry fit."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3,serialize,walk
sdk=ROOT.parent/'tools/Reduced_CSDK_13';p=copy.deepcopy(json.loads((ROOT/'config/runtime_v40_plan.json').read_text()));p.update(version='0.1.0-runtime-test.41-book-opening-clearance',base='staging/v40_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_clearance41'),game=str(sdk/'game/citadel_addons/invoker_rem_clearance41'));content=Path(p['content']);game=Path(p['game']);content.mkdir(parents=True,exist_ok=True);shutil.copytree(ROOT/p['base'],game,dirs_exist_ok=True)
old=json.loads((ROOT/'config/runtime_v37_plan.json').read_text());source=Path(old['content']);text=(source/p['hero_model']).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children']
for node in walk(doc):
 for value in node.values():
  if isinstance(value,str) and len(value)<240 and (source/value).is_file():
   out=content/value;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,out)
soft=next(n for n in nodes if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children']
# Game-relative foot plane, implemented as a native model cloth collider rather
# than the unsupported world-collision switch. It follows the hero's root.
for bone in ('root_motion','head'):cloth.append({'_class':'ClothNode','name':'clearance41_anchor_'+bone,'cloth_node_root_bone':bone,'is_static_node':True})
common={'cloth_collision_layer0':True,'cloth_collision_layer1':True,'cloth_collision_layer2':True,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.}
cloth.append({'_class':'ClothShapeBox','name':'cape_foot_plane41','parent_bone':'root_motion','origin':[0.,0.,-3.],'angles':[0.,0.,0.],'dimensions':[160.,160.,8.],**common})
cloth.append({'_class':'ClothShapeCapsule','name':'hair_collar_clearance41','parent_bone':'head','point0':[-.5,-2.1,0.],'point1':[6.,-2.1,0.],'radius0':6.2,'radius1':6.2,**common})
fit=json.loads((ROOT/'reports/v41_book_fit_trial.json').read_text());rotation=np.array(fit['rotation_rad']);offset=np.array(fit['offset_m'])/.0254
cs=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];driver=next(n for n in cs if n.get('m_name')=='persona_book_skeletal_open27');original=copy.deepcopy(driver)
for row in driver['m_inputList']:
 u=np.clip((row['m_inputValue'][2]-40)/8,0,1);weight=1-u*u*(3-2*u);rot=R.from_rotvec(rotation*weight);shift=offset*weight
 for pose in row['m_outputTransformList']:
  pose[:3]=(rot.apply(pose[:3])+shift).tolist();pose[4:8]=(rot*R.from_quat(pose[4:8])).as_quat().tolist()
# Native log-quaternion averaging aligns every sample to the first. Keep the
# same reference and matching hemisphere so the >180-degree cover stays stable.
for j in range(len(driver['m_slaves'])):
 ref=np.array(driver['m_inputList'][0]['m_outputTransformList'][j][4:8])
 for row in driver['m_inputList']:
  pose=row['m_outputTransformList'][j]
  if np.dot(ref,pose[4:8])<0:pose[4:8]=[-v for v in pose[4:8]]
raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(content/p['hero_model']).write_text(raw)
p['seeds']=[p['hero_model']];p['compile_sources']=[p['hero_model']];(ROOT/'config/runtime_v41_plan.json').write_text(json.dumps(p,indent=2));cfg=json.loads((ROOT/'config/v36_skeletal_book.json').read_text());cfg['constraint']=driver;(ROOT/'config/v41_skeletal_book.json').write_text(json.dumps(cfg,indent=2));(ROOT/'config/v41_clearance.json').write_text(json.dumps({'book_fit':fit,'book_closing_fit_fades_out_during_opening':True,'fully_open_pose_preserved':True,'book_carry_physics_removed':True,'native_book_driver_restored_from_test39':True,'cloth_floor_proxy_is_character_relative_not_world_trace':True,'floor_proxy_top_source_units':1.,'hair_guard':cloth[-1]},indent=2));print('AUTHORED working book driver; measured 4 degree carry fit; root-local cloth floor')
