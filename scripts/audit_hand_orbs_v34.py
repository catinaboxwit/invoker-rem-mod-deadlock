"""Audit compiled hero changes, particle radii and the complete Test.33 payload."""
import copy,json,math,re,subprocess
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from v23_native import R
p=json.loads((ROOT/'config/runtime_v34_plan.json').read_text());cfg=json.loads((ROOT/'config/v34_hand_orbs.json').read_text());ref=cfg['right_hand'];base=ROOT/p['base'];payload=ROOT/'staging/v34_compiled';hero=p['hero_model']+'_c';old=read(base/hero,'DATA');new=read(payload/hero,'DATA');a=copy.deepcopy(old);b=copy.deepcopy(new);om=parse_kv3(a['m_modelInfo'].pop('m_keyValueText'));nm=parse_kv3(b['m_modelInfo'].pop('m_keyValueText'));assert a==b,'Hero data outside model constraints changed';oc=om.pop('BoneConstraintList');nc=nm.pop('BoneConstraintList');assert om==nm;assert len(oc)==len(nc)
source=json.loads((ROOT/'config/v23_persona_reference.json').read_text());names=list(source['mapping'].values());old_fingers=[c for c in oc if c['_class']=='CParentConstraint' and c['m_targets'][0]['m_nBoneHash']==3782808388];new_fingers=[c for c in nc if c['_class']=='CParentConstraint' and c['m_targets'][0]['m_nBoneHash']==3782808388];assert len(new_fingers)==16
allowed={c['m_slaves'][0]['m_nBoneHash'] for c in new_fingers}|{3782808388};count=0
for x,y in zip(oc,nc):
 if x==y:continue
 assert y['m_slaves'][0]['m_nBoneHash'] in allowed
 z=copy.deepcopy(y)
 for k in ('m_qOffset','m_vOffset'):z['m_targets'][0][k]=x['m_targets'][0][k]
 assert x==z,'Unexpected constraint field change';count+=1
assert count==17,count
for name,c in zip(names,new_fingers):
 wanted=ref['finger_frames_relative_hand'][name];actual=c['m_targets'][0];assert math.dist(actual['m_vOffset'],wanted['position_source'])<1e-5;assert (R.from_quat(actual['m_qOffset']).inv()*R.from_quat(wanted['rotation_xyzw'])).magnitude()<1e-5
wrist=next(c for c in nc if c['_class']=='COrientConstraint' and c['m_slaves'][0]['m_nBoneHash']==3782808388);assert (R.from_quat(wrist['m_targets'][0]['m_qOffset']).inv()*R.from_quat(ref['wrist_relative_forearm_xyzw'])).magnitude()<1e-5
for tag in (b'MVTX',b'MIDX',b'PHYS'):
 assert [d for t,d in blocks((base/hero).read_bytes())[1] if t==tag]==[d for t,d in blocks((payload/hero).read_bytes())[1] if t==tag],tag
def mdats(path):
 raw=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(path),'-b','MDAT'],encoding='utf8');return [parse_kv3(re.sub(r'#\[.*?\]','[]',s,flags=re.S)) for s in raw.split('--- Data for block "MDAT" ---')[1:]]
attachments=[]
for x,y in zip(mdats(base/hero),mdats(payload/hero)):
 aa=x.pop('m_attachments');bb=y.pop('m_attachments');assert x==y;assert len(aa)==len(bb)
 for u,v in zip(aa,bb):
  if u==v:continue
  assert u['key']==v['key'] and v['key'] in ('iv_orb_cluster22','muzzle_fx');z=copy.deepcopy(v);assert math.dist(v['value']['m_vInfluenceOffsets'][0],ref['orb_attachment_offset_source'])<1e-5;assert v['value']['m_influenceNames'][0]=='hand_R';z['value']['m_vInfluenceOffsets']=u['value']['m_vInfluenceOffsets'];assert z==u;attachments.append(v['key'])
assert set(attachments)=={'iv_orb_cluster22','muzzle_fx'}
fx=[]
for row in cfg['effects']:
 path=row['path']+'_c';x=read(base/path,'DATA');y=read(payload/path,'DATA');assert len(x['m_Renderers'])==len(y['m_Renderers'])
 for before,after in zip(x['m_Renderers'],y['m_Renderers']):
  assert before['_class']==after['_class'];oldscale=before.get('m_flRadiusScale',1.);newscale=after.get('m_flRadiusScale',1.);oldscale=oldscale.get('m_flLiteralValue',1.) if isinstance(oldscale,dict) else oldscale;newscale=newscale.get('m_flLiteralValue',1.) if isinstance(newscale,dict) else newscale;assert abs(newscale-oldscale*.5)<1e-6,(path,newscale,oldscale)
 for k in ('m_Emitters','m_Children','m_nMaxParticles','m_flConstantLifespan'):
  assert x.get(k)==y.get(k),(path,k)
 fx.append({'path':path,'renderer_radius_ratio':.5})
for orb in ('quas','wex','exort'):
 path=f'particles/invoker_rem/hand22/{orb}_orbit.vpcf_c';x=read(base/path,'DATA');y=read(payload/path,'DATA');assert x['m_Operators']==y['m_Operators'];assert x['m_Children']==y['m_Children'];assert x['m_Emitters']==y['m_Emitters']
 for before,after in zip(x['m_Initializers'],y['m_Initializers']):
  for k in ('m_vecMin','m_vecMax'):assert np.max(np.abs(np.array(before[k])*1.3-after[k]))<1e-5
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};before={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==before;changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={n+'_c' for n in p['seeds']},changed
pose=json.loads((ROOT/'reports/v34_pose_review.json').read_text());assert pose['passed'];assert all((base/n).read_bytes()==(payload/n).read_bytes() for n in owned-changed)
report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test33_resources':len(owned-changed),'changed_constraints':count,'right_hand_only':True,'left_hand_book_head_and_neck_constraints_unchanged':True,'all_mesh_vertex_index_buffers_skin_uvs_bind_skeleton_and_physics_byte_identical':True,'all_animation_graph_and_clip_resources_byte_identical_to_test33':True,'all_voice_projectile_helper_and_audio_resources_byte_identical':True,'soul_container_unchanged_waiting_for_user_model':True,'compiled_effect_radius_checks':fx,'native_physics_particles_or_game_graph_executed':False,'live_game_tested':False};(ROOT/'reports/v34_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT AUDIT PASSED',len(changed),'changed;',len(owned-changed),'identical')
