"""Guard against the Test.40 book regression and audit compiled clearance changes."""
import copy,json,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from audit_v13_mesh import load
p=json.loads((ROOT/'config/runtime_v41_plan.json').read_text());payload=ROOT/'staging/v41_compiled';base=ROOT/p['base'];reference=ROOT/'staging/v39_compiled';owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==previous
changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={p['hero_model']+'_c'}
a=read(reference/(p['hero_model']+'_c'),'DATA');b=read(payload/(p['hero_model']+'_c'),'DATA');assert set(a)==set(b)
for k in a:
 if k not in ('m_modelSkeleton','m_modelInfo'):assert a[k]==b[k],k
sa=a['m_modelSkeleton'];sb=b['m_modelSkeleton']
for k in sa:
 if k!='m_nFlag':assert sa[k]==sb[k],k
flagdiff={n for i,n in enumerate(sa['m_boneName']) if sa['m_nFlag'][i]!=sb['m_nFlag'][i]};assert flagdiff=={'root_motion','head'}
for name in ['pillow_0','pillow_1','tail_7','tail_8']+[n for n in sa['m_boneName'] if n.startswith(('iv_book27_','iv_band36_','iv_strap36_'))]:
 i=sa['m_boneName'].index(name);assert sa['m_nFlag'][i]==sb['m_nFlag'][i],name
ma=parse_kv3(a['m_modelInfo']['m_keyValueText']);mb=parse_kv3(b['m_modelInfo']['m_keyValueText']);keys=[k for k in ma if ma[k]!=mb[k]];assert keys==['BoneConstraintList'];ca=ma['BoneConstraintList'];cb=mb['BoneConstraintList'];assert len(ca)==len(cb);count=0
for x,y in zip(ca,cb):
 if x==y:continue
 assert x.get('m_name')==y.get('m_name')=='persona_book_skeletal_open27';count+=1
 z=copy.deepcopy(y);z['m_inputList']=x['m_inputList'];assert z==x
 for old,new in zip(x['m_inputList'],y['m_inputList']):
  assert old['m_inputValue']==new['m_inputValue']
  if old['m_inputValue'][2]==48:
   for o,n in zip(old['m_outputTransformList'],new['m_outputTransformList']):
    assert np.linalg.norm(np.array(o[:3])-n[:3])<1e-5
    assert (R.from_quat(o[4:8]).inv()*R.from_quat(n[4:8])).magnitude()<1e-5
assert count==1
fa=read(reference/(p['hero_model']+'_c'),'PHYS')['m_pFeModel'];fb=read(payload/(p['hero_model']+'_c'),'PHYS')['m_pFeModel'];names=fb['m_CtrlName'];assert not any('book_' in n or 'pillow' in n for n in names)
for i,n in enumerate(fa['m_CtrlName']):
 j=names.index(n)
 for key in ('m_NodeInvMasses','m_NodeIntegrator','m_InitPose'):assert fa[key][i]==fb[key][j],(n,key)
assert not fb['m_WorldCollisionNodes'];assert len(fb['m_BoxRigids'])==1
box=fb['m_BoxRigids'][0];assert names[box['nNode']]=='root_motion' and box['nCollisionMask']==15;assert box['tmFrame2'][2]+box['vSize'][2]==1
assert len(fb['m_TaperedCapsuleRigids'])==len(fa['m_TaperedCapsuleRigids'])+1;assert names[fb['m_TaperedCapsuleRigids'][-1]['nNode']]=='head'
# Everything rendered, including hand loop and original page weights, stays exact.
old=load('v36_open_book.gltf');new=load('v41_open_book.gltf');assert len(old)==len(new);poserr=weighterr=0.
for x,y in zip(old,new):
 assert x['material']==y['material'] and x['indices']==y['indices'];assert len(x['positions'])==len(y['positions']);poserr=max(poserr,max(math.dist(u,v) for u,v in zip(x['positions'],y['positions'])))
 for u,v in zip(x.get('skin',[]),y.get('skin',[])):weighterr=max(weighterr,max(abs(u.get(n,0)-v.get(n,0)) for n in set(u)|set(v)))
assert poserr==weighterr==0
opening=json.loads((ROOT/'reports/v41_book_opening_review.json').read_text());straps=json.loads((ROOT/'reports/v41_book_pose_review.json').read_text());assert opening['passed'] and straps['passed'];fit=json.loads((ROOT/'reports/v41_book_fit_trial.json').read_text());assert fit['minimum_clearance_gain']>.024
report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test40_resources':len(owned-changed),'original_book_carry_clock_and_page_flags_restored_to_test39':True,'no_book_or_pillow_physics_controls':True,'fully_open_book_pose_unchanged':True,'book_stays_closed_for_half_second_then_opens_in_reconstruction':True,'opening_review':opening,'strap_core_intersections':sum(r['strap_core_intersections'] for r in straps['samples']),'compiled_mesh_and_skin_difference':0,'old_cloth_inverse_masses_integrators_and_init_poses_preserved':True,'character_relative_floor_box_compiled':True,'terrain_collision_or_slope_tracking':False,'hair_collar_model_collider_compiled':True,'closed_carry_fit_predicted_gain_m':fit,'all_jump_fix_pages_core_voices_orbs_and_other_resources_byte_identical_test40':True,'live_game_tested':False,'native_physics_or_full_game_graph_executed':False}
(ROOT/'reports/v41_content_audit.json').write_text(json.dumps(report,indent=2));(ROOT/'reports/v41_pose_review.json').write_text(json.dumps(report,indent=2));print('BOOK REGRESSION / CLEARANCE AUDIT PASSED',len(owned),'resources;',len(changed),'changed;',len(owned-changed),'identical')
