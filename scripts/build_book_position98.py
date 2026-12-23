"""Restore pre97 book rotations; reading-only translation within its page plane."""
import copy,hashlib,json,re,shutil
from pathlib import Path
import numpy as np
from outfit91_common import ROOT,loadplan
from runtime_common import parse_kv3,serialize
from book_orientation_v44 import Driver,Skin,metadata_string,replace_metadata_string
from kv3_resource_writer import blocks,replace_data
from inspect_secondary_motion import read
from package_dmm import pack
old=loadplan(97);p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.98-book-position-clearance',base='staging/v97_compiled',payload='staging/v98_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_bookposition98'),game=str(sdk/'game/citadel_addons/invoker_rem_bookposition98'))
content,game,base,payload=Path(p['content']),Path(p['game']),ROOT/p['base'],ROOT/p['payload'];shutil.copytree(Path(old['content']),content,dirs_exist_ok=True);shutil.copytree(base,game,dirs_exist_ok=True);shutil.copytree(base,payload,dirs_exist_ok=True);out=ROOT/'reports/build98';out.mkdir(exist_ok=True)
name=p['hero_model']+'_c';raw=(base/name).read_bytes();data=dict(blocks(raw)[1])[b'DATA'];text=metadata_string(data);meta=parse_kv3(text);before=copy.deepcopy(meta);m96=parse_kv3(metadata_string(dict(blocks((ROOT/'staging/v96_compiled'/name).read_bytes())[1])[b'DATA']));index=next(i for i,c in enumerate(meta['BoneConstraintList']) if c.get('m_name')=='persona_book_skeletal_open27');original=copy.deepcopy(next(c for c in m96['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27'));book=copy.deepcopy(original);candidates=json.loads((out/'position_final_probe.json').read_text())['candidates'];choice=next(c for c in candidates if c.get('plane_slide') and c['max_intersections']==0 and c['tilt_degrees']==0);offset=np.array(choice['local_offset_m'])*1.02
def blend(z):
 u=float(np.clip((z-40)/8,0,1));return u*u*(3-2*u)
for sample in book['m_inputList']:
 amount=blend(sample['m_inputValue'][2]);poses=np.array(sample['m_outputTransformList']);poses[:,:3]+=offset/.0254*amount;sample['m_outputTransformList']=poses.tolist()
meta['BoneConstraintList'][index]=book
for a,b in zip(original['m_inputList'],book['m_inputList']):assert np.array_equal(np.array(a['m_outputTransformList'])[:,3:],np.array(b['m_outputTransformList'])[:,3:])
da,db=Driver(original),Driver(book);skin=Skin(content/p['native_case_dmx'],original);closed=0.;err=0.;qerr=0.;last=None;step=0.
for z in np.unique(np.r_[np.linspace(0,40,81),np.linspace(40,48,257)]):
 a,b=da.at(z),db.at(z);assert np.array_equal(a[:,4:],b[:,4:]);wanted=skin.core_positions(a)+offset/.0254*blend(z);actual=skin.core_positions(b);err=max(err,float(np.linalg.norm(actual-wanted,axis=1).max())*.0254)
 if z<=40:closed=max(closed,float(np.linalg.norm(actual-skin.core_positions(a),axis=1).max())*.0254)
 if z>=40 and last is not None:step=max(step,float(np.linalg.norm(actual-last,axis=1).max())*.0254)
 if z>=40:last=actual
assert closed<1e-7 and err<.001 and step<.035,(closed,err,step)
newtext=text.splitlines()[0]+'\n'+serialize(meta)+'\n';blob=replace_data(raw,replace_metadata_string(data,newtext));(payload/name).write_bytes(blob);(game/name).write_bytes(blob);assert all(a==b for a,b in zip(blocks(raw)[1],blocks(blob)[1]) if a[0]!=b'DATA');assert parse_kv3(metadata_string(dict(blocks(blob)[1])[b'DATA']))==meta
source=content/p['hero_model'];doc=parse_kv3(source.read_text());cs=next(c for c in doc['rootNode']['children'] if c['_class']=='AnimConstraintList')['children'];j=next(i for i,c in enumerate(cs) if c.get('m_name')==book['m_name']);replacement=copy.deepcopy(book);replacement['_class']=cs[j]['_class'];cs[j]=replacement;st=source.read_text().splitlines()[0]+'\n'+serialize(doc)+'\n';st=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',st);st=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',st);source.write_text(st)
protected={}
for build in (96,97):
 r=json.loads((ROOT/f'reports/v{build}_package_audit.json').read_text());f=Path(r['modsite_zip']);assert hashlib.sha256(f.read_bytes()).hexdigest()==r['modsite_zip_sha256'];protected[str(f)]=r['modsite_zip_sha256']
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*_c')};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*_c')};changed=[n for n in sorted(owned) if (base/n).read_bytes()!=(payload/n).read_bytes()];assert changed==[name]
stage={'passed':True,'base_build':97,'changed_resources':changed,'added_resources':[],'removed_resources':[],'payload_hashes':{name:hashlib.sha256(blob).hexdigest()},'all_non_DATA_model_blocks_byte_exact97':True,'all_geometry_skin_physics_materials_particles_exact97':True,'only_book_pose_metadata_changed':True,'book_rotations_and_scales_exact96':True,'book_closed_carry_preserved':True,'book_closed_max_error_m':closed,'book_translation_target_max_error_m':err,'book_dense_step_max_m':step,'book_added_rotation_degrees':0,'book_scale_multiplier':1.,'reading_slide_local_m':offset.tolist(),'reading_slide_distance_m':float(np.linalg.norm(offset)),'reference_world_slide_blender_m':(np.array(choice['world_offset_m'])*1.02).tolist(),'new_runtime_controls_or_guards':0,'native_game_executed':False}
(ROOT/'config/runtime_v98_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/v98_staging.json').write_text(json.dumps(stage,indent=2));(ROOT/'reports/v98_content_audit.json').write_text(json.dumps(stage,indent=2));(out/'authoring.json').write_text(json.dumps({**stage,'protected_archives':protected,'candidate':choice},indent=2));(ROOT/'reports/v98_model.json').write_text(json.dumps(read(payload/name,'DATA'),indent=2));shutil.copy2(ROOT/'reports/v97_physics.json',ROOT/'reports/v98_physics.json');pack(payload,ROOT/'reports/v98_review.vpk');review=ROOT/'staging/v98_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v97_review_game/gameinfo.gi').read_text().replace('v97_compiled','v98_compiled'));print('BUILT98: rotations/scales restored exactly96; slide cm',np.linalg.norm(offset)*100,'closed error',closed,'translation error',err,flush=True)
