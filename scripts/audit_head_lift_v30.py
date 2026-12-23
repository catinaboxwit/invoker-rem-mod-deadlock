"""Limit test.30 to the two reading clips and verify their native contract."""
import json
from pathlib import Path
from runtime_common import ROOT
from v23_native import dm,channels
from inspect_secondary_motion import read
p=json.loads((ROOT/'config/runtime_v30_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v29_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/'staging/v30_compiled';owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};before={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==before and len(owned)==2166;changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()};expected={r['override']+'_c' for r in p['clips']};assert changed==expected
for row,prior in zip(p['clips'],old['clips']):
 a=channels(dm.load(str(Path(old['content'])/prior['dmx'])));b=channels(dm.load(str(Path(p['content'])/row['dmx'])));assert set(a)==set(b)
 for k in a:
  if k!=('head','orientation'):assert str(a[k]['log']['layers'][0])==str(b[k]['log']['layers'][0]),k
 a=read(base/(row['override']+'_c'),'DATA');b=read(payload/(row['override']+'_c'),'DATA')
 for k in ('m_nNumFrames','m_flDuration','m_bIsAdditive','m_skeleton','m_syncTrack','m_rootMotion','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):assert a[k]==b[k],k
pose=json.loads((ROOT/'reports/v30_pose_review.json').read_text());assert pose['passed'];assert all(s['additional_upward_rotation_degrees']==30 for r in pose['head_lift_30_degrees'] if r['clip']=='out_of_combat_stand_idle' for s in r['samples']);report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test29_resources':len(owned-changed),'additional_upward_head_rotation_degrees':30,'source_head_orientation_only':True,'compiled_rotation_and_native_clip_contract_verified':True,'hero_book_physics_effects_audio_and_all_other_resources_identical':True,'live_game_tested':False};(ROOT/'reports/v30_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDITED only two head-animation clips changed;',len(owned-changed),'resources identical')
