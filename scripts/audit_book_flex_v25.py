"""Verify runtime flex registration, native idle tracks, and the narrow payload delta."""
import json,struct
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from v23_native import dm,channels
plan=json.loads((ROOT/'config/runtime_v25_plan.json').read_text());BASE=ROOT/plan['base'];PAYLOAD=ROOT/'staging/v25_compiled';GAME=Path(plan['game']);CONTENT=Path(plan['content']);model=plan['hero_model']+'_c'
o=read(BASE/model,'DATA');n=read(PAYLOAD/model,'DATA');om=parse_kv3(o['m_modelInfo']['m_keyValueText']);nm=parse_kv3(n['m_modelInfo']['m_keyValueText']);expectedmeta=json.loads(json.dumps(om));expectedmeta['BoneConstraintList']=[c for c in om['BoneConstraintList'] if not c.get('m_sMorphChannelName','').startswith('iv_book_open_')];assert nm==expectedmeta
assert len(o['m_boneFlexDrivers'])==0 and len(n['m_boneFlexDrivers'])==1;driver=n['m_boneFlexDrivers'][0];assert driver['m_boneName']=='tail_8' and len(driver['m_controls'])==8
for i,c in enumerate(driver['m_controls']):assert c['m_nBoneComponent']=='MODEL_BONE_FLEX_TZ' and c['m_flexController']==f'iv_book_open_{i+1:02}' and c['m_flMin']==40+i and c['m_flMax']==41+i
index=n['m_modelSkeleton']['m_boneName'].index('tail_8');assert n['m_modelSkeleton']['m_nFlag'][index]==o['m_modelSkeleton']['m_nFlag'][index]|4;assert n['m_modelInfo']['m_nFlags']==o['m_modelInfo']['m_nFlags']|0x200000
normalized=json.loads(json.dumps(n));normalized['m_boneFlexDrivers']=o['m_boneFlexDrivers'];normalized['m_modelSkeleton']['m_nFlag'][index]=o['m_modelSkeleton']['m_nFlag'][index];normalized['m_modelInfo']['m_nFlags']=o['m_modelInfo']['m_nFlags'];normalized['m_modelInfo']['m_keyValueText']=o['m_modelInfo']['m_keyValueText'];assert normalized==o
for (tag,a),(tag2,b) in zip(blocks((BASE/model).read_bytes())[1],blocks((PAYLOAD/model).read_bytes())[1]):
 assert tag==tag2
 if tag not in (b'DATA',b'RED2'):assert a==b,tag
contracts=[]
for row in plan['clips']:
 root=ROOT/'assets/v24_reference/deadlock/models/heroes_wip/familiar/clips';before=read(root/(row['name']+'.vnmclip_c'),'DATA');after=read(PAYLOAD/(row['override']+'_c'),'DATA')
 for key in ('m_nNumFrames','m_flDuration','m_bIsAdditive','m_skeleton','m_syncTrack','m_rootMotion','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):assert before[key]==after[key],key
 sc=channels(dm.load(str(root/(row['name']+'.dmx'))));cc=channels(dm.load(str(CONTENT/row['dmx'])));assert set(sc)==set(cc)
 for key in sc:
  if key!=('tail_8','position'):assert str(sc[key]['log']['layers'][0])==str(cc[key]['log']['layers'][0]),(row['name'],key)
 a=np.array([list(v) for v in sc[('tail_8','position')]['log']['layers'][0]['values']]);b=np.array([list(v) for v in cc[('tail_8','position')]['log']['layers'][0]['values']]);assert np.array_equal(a[:,:2],b[:,:2]);assert max(abs(a[:,2]))<.01
 contracts.append({'name':row['name'],'frames':after['m_nNumFrames'],'seconds':after['m_flDuration'],'only_unused_guide_Z_changes_from_stock':True})
owned={p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()};base={p.relative_to(BASE).as_posix() for p in BASE.rglob('*') if p.is_file()};assert owned==base and len(owned)==2158
changed={p for p in owned if (PAYLOAD/p).read_bytes()!=(BASE/p).read_bytes()};assert changed=={model}|{r['override']+'_c' for r in plan['clips']}
for p in changed:assert (PAYLOAD/p).read_bytes()==(GAME/p).read_bytes()
assert json.loads((ROOT/'reports/v25_native_driver_patch.json').read_text())['passed'];pose=json.loads((ROOT/'reports/v25_pose_review.json').read_text());assert pose['passed']
report={'passed':True,'compiled_resources':len(owned),'unchanged_test24_resources':len(owned-changed),'changed_or_added_resources':sorted(changed),'native_bone_flex_driver_registered':True,'guide_flag_BONEFLEXDRIVER_set':True,'model_flag_ANIMATION_DRIVEN_FLEXES_set':True,'obsolete_dot_to_morph_constraints_removed':8,'all_other_DATA_values_preserved_except_metadata_whitespace':True,'all_model_blocks_except_DATA_and_compile_provenance_RED2_byte_identical_test24':True,'native_idle_body_arm_motion_timing_events_sync_preserved':contracts,'book_geometry_skin_morph_rules_atlases_physics_unchanged':True,'render_bind_and_stock_sampling_skeleton_and_graphs_unchanged':True,'all_voices_orbs_helper_cloth_and_movement_unchanged':True,'native_schema_source':'https://s2v.app/SchemaExplorer/deadlock/modellib/ModelBoneFlexDriver_t','live_game_tested':False,'full_graph_or_physics_executed_offline':False}
(ROOT/'reports/v25_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT AUDIT PASSED; native driver registered;',len(changed),'changed resources')
