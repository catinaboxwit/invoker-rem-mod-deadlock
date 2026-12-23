"""Audit the compiled half-turn and preservation of Test.43's accepted assets."""
import copy,json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from book_orientation_v44 import Driver,Skin,flipped,metadata_string,string_buffer

p=json.loads((ROOT/'config/runtime_v44_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['hero_model']+'_c';a=(base/name).read_bytes();b=(payload/name).read_bytes();ba=dict(blocks(a)[1]);bb=dict(blocks(b)[1]);assert ba.keys()==bb.keys()
for tag in ba:
    if tag!=b'DATA':assert ba[tag]==bb[tag],tag
rawa,_=string_buffer(ba[b'DATA']);rawb,_=string_buffer(bb[b'DATA']);lena=int.from_bytes(ba[b'DATA'][28:32],'little');lenb=int.from_bytes(bb[b'DATA'][28:32],'little');ma=metadata_string(ba[b'DATA']);mb=metadata_string(bb[b'DATA']);assert rawa[:lena].replace(ma.encode(),b'BOOK')==rawb[:lenb].replace(mb.encode(),b'BOOK');assert rawa[(lena+3)//4*4:]==rawb[(lenb+3)//4*4:];assert ba[b'DATA'][120+int.from_bytes(ba[b'DATA'][76:80],'little'):]==bb[b'DATA'][120+int.from_bytes(bb[b'DATA'][76:80],'little'):]
da=parse_kv3(ma);db=parse_kv3(mb);old=next(c for c in da['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27');new=next(c for c in db['BoneConstraintList'] if c.get('m_name')==old['m_name']);changedlist=new['m_inputList'];new['m_inputList']=copy.deepcopy(old['m_inputList']);assert da==db;new['m_inputList']=changedlist
oldriver=Driver(old);newdriver=Driver(new);skin=Skin(Path(p['content'])/p['native_case_dmx'],old);cfg=json.loads((ROOT/'config/v44_book_orientation.json').read_text());normal=np.array(cfg['normal_in_book_root_frame']);maxerr=0.;closederr=0.;maxstep=0.;last=None;rows=[]
for z in np.unique(np.r_[np.linspace(0,40,41),np.linspace(40,48,257)]):
    before=oldriver.at(z);actual=newdriver.at(z);wanted,rot,center=flipped(before,skin,normal,z);verts=skin.core_positions(actual);expected=skin.core_positions(wanted);error=float(np.max(np.linalg.norm(verts-expected,axis=1)))*.0254;maxerr=max(maxerr,error)
    if z<=40:closederr=max(closederr,error)
    if z>=40 and last is not None:maxstep=max(maxstep,float(np.max(np.linalg.norm(verts-last,axis=1)))*.0254)
    if z>=40:last=verts
    rows.append({'clock':float(z),'maximum_surface_error_from_rigid_flip_m':error})
print('surface approximation error',maxerr,'closed error',closederr,'max step',maxstep,flush=True);assert maxerr<.003;assert closederr<1e-8;assert maxstep<.035
before=oldriver.at(48);actual=newdriver.at(48);rot=R.from_quat(actual[skin.root,4:8])*R.from_quat(before[skin.root,4:8]).inv();assert abs(rot.magnitude()-np.pi)<1e-6;assert np.linalg.norm(skin.core_positions(actual).mean(0)-skin.core_positions(before).mean(0))<1e-6
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==previous;changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={name}
model=read(payload/name,'DATA');(ROOT/'reports/v44_model.json').write_text(json.dumps(model,indent=2));report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test43_resources':len(owned)-1,'all_other_native_model_blocks_byte_identical':True,'native_data_numeric_and_type_lanes_byte_identical':True,'all_other_metadata_text_and_resource_annotations_exact':True,'only_reading_book_pose_samples_changed':True,'full_open_rotation_degrees':float(rot.magnitude()*180/np.pi),'book_center_preserved':True,'cloth_neck_mesh_skin_skeleton_orbs_gaze_audio_and_animations_preserved':True,'closed_carry_surface_error_m':closederr,'sampled_opening_poses':len(rows),'maximum_rigid_surface_approximation_error_m':maxerr,'maximum_dense_opening_sample_step_m':maxstep,'samples':rows,'live_game_tested':False};(ROOT/'reports/v44_content_audit.json').write_text(json.dumps(report,indent=2));print('BOOK ORIENTATION AUDIT PASSED',len(owned),'resources;',len(owned)-1,'unchanged')
