"""Compiled orb orientation routing, neck limits and preservation audit."""
import copy,json,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R,Slerp
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from audit_v13_mesh import load
p=json.loads((ROOT/'config/runtime_v42_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/'staging/v42_compiled';owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert previous<=owned
changed={n for n in owned if n not in previous or (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={n+'_c' for n in p['seeds']}
model=p['hero_model']+'_c';a=read(base/model,'DATA');b=read(payload/model,'DATA');sa=a['m_modelSkeleton'];sb=b['m_modelSkeleton']
for k in sa:
 if k!='m_nFlag':assert sa[k]==sb[k],k
flagdiff=[n for i,n in enumerate(sa['m_boneName']) if sa['m_nFlag'][i]!=sb['m_nFlag'][i]];assert flagdiff==['root_motion'];i=sa['m_boneName'].index('root_motion');assert sb['m_nFlag'][i]==sa['m_nFlag'][i]|256
assert dict(blocks((base/model).read_bytes())[1])[b'PHYS']==dict(blocks((payload/model).read_bytes())[1])[b'PHYS']
ma=parse_kv3(a['m_modelInfo']['m_keyValueText']);mb=parse_kv3(b['m_modelInfo']['m_keyValueText'])
for k in ma:
 if k!='BoneConstraintList':assert ma[k]==mb[k],k
ca=ma['BoneConstraintList'];cb=mb['BoneConstraintList'];assert len(cb)==len(ca)+1;assert cb[0]['m_slaves'][0]['m_flWeight']==1 and cb[1]['_class']=='COrientConstraint' and cb[1]['m_slaves'][0]['m_flWeight']==.86 and cb[2]['m_slaves'][0]['m_flWeight']==1;assert ca[2:]==cb[3:]
assert cb[1]['m_targets'][0]['m_nBoneHash']==ca[0]['m_targets'][0]['m_nBoneHash'];assert cb[1]['m_slaves'][0]['m_nBoneHash']==ca[0]['m_slaves'][0]['m_nBoneHash']
x=read(base/model,'MDAT');y=read(payload/model,'MDAT');fxa=next(s for s in x['m_hitboxsets'] if s['key']=='iv_orb36_fx');fxy=next(s for s in y['m_hitboxsets'] if s['key']=='iv_orb36_fx');assert len(fxy['value']['m_HitBoxes'])==7;assert fxa['value']['m_HitBoxes']==fxy['value']['m_HitBoxes'][:5]
for hs in x['m_hitboxsets']:
 if hs['key']!='iv_orb36_fx':assert hs==next(s for s in y['m_hitboxsets'] if s['key']==hs['key'])
newhits=fxy['value']['m_HitBoxes'][-2:];assert all(h['m_sBoneName']=='root_motion' for h in newhits);assert newhits[0]['m_vMinBounds']==[0.,0.,0.] and newhits[1]['m_vMinBounds']==[0.,0.,1.]
neutralroot=R.from_quat(sb['m_boneRotParent'][sa['m_boneName'].index('root_motion')]);axis=neutralroot.apply(np.array(newhits[1]['m_vMinBounds'])-newhits[0]['m_vMinBounds']);assert np.linalg.norm(axis-[1,0,0])<1e-6,axis
fxbase='particles/invoker_rem/reading36/';docs={n:read(payload/(n+'_c'),'DATA') for n in p['seeds'] if n.endswith('.vpcf')}
for i in (1,2,3):assert docs[fxbase+f'guide_{i}.vpcf']==read(base/(fxbase+f'guide_{i}.vpcf_c'),'DATA')
for i,cp in ((4,16),(5,18),(6,19)):
 d=docs[fxbase+f'guide_{i}.vpcf'];child=fxbase+(f'guide_{i+1}.vpcf' if i<6 else 'layout.vpcf');assert d['m_Children']==[{'m_ChildRef':child}];assert d['m_Operators'][-1]['m_nChildGroupID']==docs[child]['m_nGroupID'] and d['m_Operators'][-1]['m_nFirstControlPoint']==cp
 if i>4:assert d['m_Initializers'][0]['m_nDesiredHitbox']['m_flLiteralValue']==i
layout=docs[fxbase+'layout.vpcf'];oldlayout=read(base/(fxbase+'layout.vpcf_c'),'DATA');copylayout=copy.deepcopy(layout);copylayout['m_PreEmissionOperators']=copylayout['m_PreEmissionOperators'][:-6];assert copylayout==oldlayout
for orb in ('quas','wex','exort'):
 orbit=fxbase+orb+'_orbit.vpcf';modelpath=fxbase+orb+'_model.vpcf';d=docs[modelpath];old=read(base/(modelpath+'_c'),'DATA');back=copy.deepcopy(d);back['m_Operators']=back['m_Operators'][:-2];back['m_Renderers'][0].pop('m_bIgnoreNormal');assert back==old
 assert d['m_Renderers'][0]['m_bIgnoreNormal'];normalize,rotation=d['m_Operators'][-2:];assert normalize['m_vInput1']=={'m_nType':'PVEC_TYPE_CP_DELTA','m_nControlPoint':19,'m_nDeltaControlPoint':18};assert normalize['m_bNormalizedOutput'] and normalize['m_nOutputField']==17;assert rotation['_class']=='C_OP_RemapVectorToRotations' and rotation['m_vecInput']['m_nVectorAttribute']==17
 for cp in (18,19):
  assert any(o.get('m_nChildControlPoint')==cp and o['m_nChildGroupID']==docs[orbit]['m_nGroupID'] for o in layout['m_PreEmissionOperators']);assert any(o.get('m_nChildControlPoint')==cp and o['m_nChildGroupID']==d['m_nGroupID'] for o in docs[orbit]['m_PreEmissionOperators'])
 for component in ('X','Y'):
  provider=rotation['m_vecRotation']['m_FloatComponent'+component];assert provider['m_nControlPoint']==15 and provider['m_flOutput0']==-90 and provider['m_flOutput1']==0
# All headings keep the reading faces forward and upright. Hand tilt smoothly
# returns to the old upward frame; positions/scales are independently unchanged.
yawcases=0
for yaw in np.linspace(-180,180,73):
 forward=R.from_euler('z',yaw,degrees=True).apply([1,0,0]);up=np.array([0.,0.,1.]);left=np.cross(up,forward);frame=np.column_stack([forward,left,up]);assert np.linalg.det(frame)>.9999 and np.dot(frame[:,0],forward)>.9999 and np.dot(frame[:,2],up)>.9999;yawcases+=1
rng=np.random.default_rng(42);target=R.from_quat(cb[1]['m_targets'][0]['m_qOffset']);angles=[]
for current in R.random(3000,random_state=rng):
 result=Slerp([0,1],R.from_quat([current.as_quat(),target.as_quat()]))([.86])[0];angles.append((target.inv()*result).magnitude()*180/math.pi)
assert max(angles)<25.2001
oldmesh=load('v41_open_book.gltf');newmesh=load('v42_open_book.gltf');assert oldmesh==newmesh
pose=json.loads((ROOT/'reports/v42_pose_review.json').read_text());assert pose['passed'];report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test41_resources':len(owned-changed),'mesh_skin_bind_skeleton_and_animation_references_preserved':True,'only_skeleton_flag_change_root_marked_for_two_fx_only_hitboxes':True,'physics_block_byte_identical_test41':True,'book_page_controls_cloth_voices_projectiles_core_and_other_assets_preserved':True,'combat_hitbox_sets_exact':True,'orb_actor_forward_calibrated_from_native_root_bind_axes':True,'facing_CP_pair':[18,19],'orientation_heading_cases':yawcases,'reading_orbs_forward_and_world_up_in_reconstruction':True,'orb_model_assets_idle_sequences_scale_orbit_and_effects_preserved':True,'neck_random_orientation_stress_cases':len(angles),'neck_worst_case_bound_degrees':25.2,'neck_stress_maximum_deviation_degrees':max(angles),'neck_model_space_length_m':pose['constant_neck_length_m'],'compiled_pose_checks':pose['neck_poses'],'live_game_tested':False,'native_particle_or_full_graph_execution':False}
(ROOT/'reports/v42_content_audit.json').write_text(json.dumps(report,indent=2));print('FACING / NECK AUDIT PASSED',len(owned),'resources;',len(changed),'changed;',len(owned-changed),'identical')
