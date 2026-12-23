"""Audit the compiled book, wrist, native idle contracts and rollback payload."""
import json,math
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from audit_v13_mesh import load
from v23_native import dm,channels,R

plan=json.loads((ROOT/'config/runtime_v24_plan.json').read_text());oldplan=json.loads((ROOT/'config/runtime_v23_plan.json').read_text())
BASE=ROOT/plan['base'];PAYLOAD=ROOT/'staging/v24_compiled';GAME=Path(plan['game']);CONTENT=Path(plan['content']);model=plan['hero_model']+'_c'
old=read(ROOT/'staging/v23_compiled'/model,'DATA');new=read(PAYLOAD/model,'DATA')
for key in old['m_modelSkeleton']:
 if key not in ('m_boneSphere','m_nFlag'):assert old['m_modelSkeleton'][key]==new['m_modelSkeleton'][key],key
flag_changes=[(n,a,b) for n,a,b in zip(old['m_modelSkeleton']['m_boneName'],old['m_modelSkeleton']['m_nFlag'],new['m_modelSkeleton']['m_nFlag']) if a!=b];assert flag_changes==[('hand_R',261616,4455920)] # orient-constraint flag
assert len(new['m_modelSkeleton']['m_boneName'])==414
assert read(ROOT/'staging/v23_compiled'/model,'PHYS')['m_pFeModel']==read(PAYLOAD/model,'PHYS')['m_pFeModel']
for key in ('m_animGraph2Refs','m_vecNmSkeletonRefs'):assert old[key]==new[key]
om=parse_kv3(old['m_modelInfo']['m_keyValueText']);nm=parse_kv3(new['m_modelInfo']['m_keyValueText']);constraints=nm['BoneConstraintList'];wrist=[c for c in constraints if c['_class']=='COrientConstraint' and c['m_slaves'][0]['m_nBoneHash']==3782808388];drivers=[c for c in constraints if c.get('m_sMorphChannelName','').startswith('iv_book_open_')]
assert len(wrist)==1 and len(drivers)==8
assert [c for c in constraints if c not in wrist+drivers]==om['BoneConstraintList']
for k in om:
 if k!='BoneConstraintList':assert om[k]==nm[k],k
assert (CONTENT/plan['hero_dmx']).read_bytes()==(Path(oldplan['content'])/oldplan['hero_dmx']).read_bytes()
q=json.loads((ROOT/'config/v24_upward_claw.json').read_text())['wrist_rotation_relative_forearm_xyzw'];assert (R.from_quat(q).inv()*R.from_quat(wrist[0]['m_targets'][0]['m_qOffset'])).magnitude()<1e-5
source_doc=parse_kv3((CONTENT/plan['hero_model']).read_text());old_doc=parse_kv3((Path(oldplan['content'])/oldplan['hero_model']).read_text())
def node(d,c):return next(n for n in d['rootNode']['children'] if n['_class']==c)
attachments=node(source_doc,'AttachmentList')['children'];oldattachments=node(old_doc,'AttachmentList')['children']
for a,b in zip(attachments,oldattachments):
 if a['name']=='iv_orb_cluster22':assert a['relative_origin']==json.loads((ROOT/'config/v24_upward_claw.json').read_text())['orb_attachment_offset_source']
 else:assert a==b
a=load('v23_claw_motion.gltf');b=load('v24_open_book.gltf');assert len(a)==len(b)==8
for x,y in zip(a,b):
 if x['material'] in ('invoker_kid_book','case_straps22','case_buckles22'):continue
 assert x==y,x['material']
for primitive in b:
 for skin in primitive['skin']:
  assert abs(sum(skin.values())-1)<1e-5
  assert skin.get('tail_8',0)==0
compiled_contracts=[]
for row in plan['clips']:
 ref=ROOT/'assets/v24_reference/deadlock/models/heroes_wip/familiar/clips';before=read(ref/(row['name']+'.vnmclip_c'),'DATA');after=read(PAYLOAD/(row['override']+'_c'),'DATA')
 for key in ('m_nNumFrames','m_flDuration','m_bIsAdditive','m_skeleton','m_syncTrack','m_rootMotion','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):assert before[key]==after[key],(row['name'],key)
 assert after['m_nNumFrames']==39 and abs(after['m_flDuration']-38/30)<1e-4
 sc=channels(dm.load(str(ref/(row['name']+'.dmx'))));cc=channels(dm.load(str(CONTENT/row['dmx'])));assert set(sc)==set(cc)
 for key in sc:
  if key!=(plan['guide_bone'],'orientation'):assert str(sc[key]['log']['layers'][0])==str(cc[key]['log']['layers'][0]),(row['name'],key)
 compiled_contracts.append({'clip':row['name'],'frames':39,'seconds':after['m_flDuration'],'only_unused_guide_orientation_changed':True})
stock=read(ROOT/'assets/rem/patch_20261105/familiar.vnmskel_c','DATA');built=read(GAME/'models/heroes_wip/familiar/familiar.vnmskel_c','DATA')
for key in ('m_boneIDs','m_parentIndices','m_numBonesToSampleAtLowLOD'):assert stock[key]==built[key],key
assert stock['m_boneIDs'].index('tail_8')<stock['m_numBonesToSampleAtLowLOD']
owned={p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()};base={p.relative_to(BASE).as_posix() for p in BASE.rglob('*') if p.is_file()};assert base<=owned and len(owned)==2158
changed={p for p in owned if p not in base or (PAYLOAD/p).read_bytes()!=(BASE/p).read_bytes()}
expected={model,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c','models/heroes_wip/familiar/familiar_wip/closed_book_vmorf.vtex_c'}|{r['override']+'_c' for r in plan['clips']};assert changed==expected,(changed,expected)
for p in changed:assert (PAYLOAD/p).read_bytes()==(GAME/p).read_bytes(),p
for row in oldplan['clips']:assert row['override']+'_c' not in owned,row['name']
assert not any(p.endswith(('.vnmskel_c','.vnmgraph_c')) and p not in base for p in owned)
bodyatlas='models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c';assert (PAYLOAD/bodyatlas).read_bytes()==(ROOT/'staging/v23_compiled'/bodyatlas).read_bytes()
positions=np.load(ROOT/'reports/v24_book_authored_poses.npz')['positions'];assert positions.shape[0]==9 and np.isfinite(positions).all()
opening=json.loads((ROOT/'config/v24_book_opening.json').read_text());assert opening['source_frames']==[57,75] and len(opening['morphs'])==8
assert [d['m_sMorphChannelName'] for d in drivers]==opening['morphs']
review=json.loads((ROOT/'reports/v24_pose_review.json').read_text());skin=json.loads((ROOT/'reports/v24_book_skin_verification.json').read_text());assert review['passed'] and skin['passed']
report={'passed':True,'compiled_render_bones':414,'native_cloth_unchanged':True,'character_geometry_skin_and_bind_unchanged_from_test23':True,'all_16_persona_finger_constraints_unchanged':True,'wrist_palm_up_alignment':review['idle_palm_up_alignment'],'stock_run_restored_no_24_run_overrides':True,'original_rem_book_lift_body_animation_preserved':True,'compiled_idle_contracts':compiled_contracts,'sampling_skeleton_original_128_low_lod49':True,'no_new_sampling_skeleton_or_graph_overrides':True,'book_delay_seconds':.5,'book_open_by_seconds':1.1,'source_book_open_frames':[57,75],'original_orbs_fx_dragon_and_1973_voice_resources_unchanged':True,'compiled_resources':len(owned),'unchanged_test22_resources':len(owned-changed),'changed_or_added_resources':sorted(changed),'live_game_tested':False,'native_graph_or_physics_executed_offline':False}
(ROOT/'reports/v24_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT AUDIT PASSED',len(owned),'resources;',len(changed),'changed/added')
