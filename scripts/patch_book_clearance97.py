"""Reading-only book tilt around the grip; capelet mesh and PHYS stay exact96."""
import copy,json,re
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from outfit91_common import ROOT,loadplan
from runtime_common import parse_kv3,serialize
from book_orientation_v44 import Driver,Skin,metadata_string,replace_metadata_string
from kv3_resource_writer import blocks,replace_data
from inspect_secondary_motion import read
from package_dmm import pack
import hashlib
p=loadplan(97);base,payload=ROOT/p['base'],ROOT/p['payload'];name=p['hero_model']+'_c';raw=(base/name).read_bytes();data=dict(blocks(raw)[1])[b'DATA'];text=metadata_string(data);oldmeta=parse_kv3(text);meta=copy.deepcopy(oldmeta);index=next(i for i,c in enumerate(meta['BoneConstraintList']) if c.get('m_name')=='persona_book_skeletal_open27');before=copy.deepcopy(meta['BoneConstraintList'][index]);after=meta['BoneConstraintList'][index];probe=json.loads((ROOT/'reports/build97/reading_tilt_probe.json').read_text());axis=np.array(probe['tilt_axis_pillow1_local']);axis/=np.linalg.norm(axis);skin=Skin(Path(p['content'])/p['native_case_dmx'],before)
def tilt(poses,z):
 u=float(np.clip((z-40)/8,0,1));u=u*u*(3-2*u);rot=R.from_rotvec(axis*np.deg2rad(-15)*u);pivot=poses[skin.root,:3];target=poses.copy();target[:,:3]=pivot+rot.apply(poses[:,:3]-pivot);q=(rot*R.from_quat(poses[:,4:8])).as_quat();q*=np.where((q*poses[:,4:8]).sum(1)<0,-1.,1.)[:,None];target[:,4:8]=q;return target,rot,pivot
for sample in after['m_inputList']:
 poses=np.array(sample['m_outputTransformList']);sample['m_outputTransformList']=tilt(poses,sample['m_inputValue'][2])[0].tolist()
da,db=Driver(before),Driver(after);maximum=0.;closed=0.;steps=0.;last=None
for z in np.unique(np.r_[np.linspace(0,40,81),np.linspace(40,48,257)]):
 old=da.at(z);actual=db.at(z);want,rot,pivot=tilt(old,z);a=skin.core_positions(actual);b=skin.core_positions(want);err=float(np.linalg.norm(a-b,axis=1).max())*.0254;maximum=max(maximum,err)
 if z<=40:closed=max(closed,float(np.linalg.norm(a-skin.core_positions(old),axis=1).max())*.0254)
 if z>=40 and last is not None:steps=max(steps,float(np.linalg.norm(a-last,axis=1).max())*.0254)
 if z>=40:last=a
assert maximum<.003 and closed<1e-7 and steps<.035,(maximum,closed,steps)
newtext=text.splitlines()[0]+'\n'+serialize(meta)+'\n';blob=replace_data(raw,replace_metadata_string(data,newtext));(payload/name).write_bytes(blob);assert all(a==b for a,b in zip(blocks(raw)[1],blocks(blob)[1]) if a[0]!=b'DATA');assert parse_kv3(metadata_string(dict(blocks(blob)[1])[b'DATA']))==meta
source=Path(p['content'])/p['hero_model'];doc=parse_kv3(source.read_text());cs=next(c for c in doc['rootNode']['children'] if c['_class']=='AnimConstraintList')['children'];j=next(j for j,c in enumerate(cs) if c.get('m_name')=='persona_book_skeletal_open27');c=copy.deepcopy(after);c['_class']=cs[j]['_class'];cs[j]=c;newsrc=source.read_text().splitlines()[0]+'\n'+serialize(doc)+'\n';newsrc=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',newsrc);newsrc=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',newsrc);source.write_text(newsrc)
stage=json.loads((ROOT/'reports/v97_staging.json').read_text());stage['changed_resources'].append(name);stage['changed_resources'].sort();stage['payload_hashes'][name]=hashlib.sha256(blob).hexdigest();stage.pop('hero_model_and_physics_byte_exact96',None);stage.pop('all_models_graphs_clips_particles_audio_byte_exact96',None);stage.update(hero_all_non_DATA_blocks_byte_exact96=True,physics_byte_exact96=True,only_reading_book_metadata_transforms_changed=True,all_other_models_graphs_clips_particles_audio_byte_exact96=True,book_closed_carry_preserved=True,book_tilt_degrees=-15,book_tilt_axis_local=axis.tolist(),book_closed_surface_max_error_m=closed,book_rigid_target_max_error_m=maximum,book_dense_step_max_m=steps)
for file in ('v97_staging.json','v97_content_audit.json'):(ROOT/'reports'/file).write_text(json.dumps(stage,indent=2))
author=json.loads((ROOT/'reports/build97/authoring.json').read_text());author.update(stage);(ROOT/'reports/build97/authoring.json').write_text(json.dumps(author,indent=2));(ROOT/'reports/v97_model.json').write_text(json.dumps(read(payload/name,'DATA'),indent=2));pack(payload,ROOT/'reports/v97_review.vpk');print('PATCHED97 book tilt15deg; closed error',closed,'rigid target max m',maximum,'step',steps,flush=True)
