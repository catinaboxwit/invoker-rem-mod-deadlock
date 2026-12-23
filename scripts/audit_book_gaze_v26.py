"""Verify a head-orientation-only change to the two existing native idle clips."""
import json,math
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from inspect_secondary_motion import read
from v23_native import dm,channels,R
p=json.loads((ROOT/'config/runtime_v26_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v25_plan.json').read_text());BASE=ROOT/p['base'];PAYLOAD=ROOT/'staging/v26_compiled';GAME=Path(p['game']);CONTENT=Path(p['content']);rows=[]
for row,previous in zip(p['clips'],old['clips']):
 before=read(BASE/(row['override']+'_c'),'DATA');after=read(PAYLOAD/(row['override']+'_c'),'DATA')
 for key in ('m_nNumFrames','m_flDuration','m_bIsAdditive','m_skeleton','m_syncTrack','m_rootMotion','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):assert before[key]==after[key],key
 sc=channels(dm.load(str(Path(old['content'])/previous['dmx'])));cc=channels(dm.load(str(CONTENT/row['dmx'])));assert set(sc)==set(cc)
 for key in sc:
  if key!=('head','orientation'):assert str(sc[key]['log']['layers'][0])==str(cc[key]['log']['layers'][0]),(row['name'],key)
 head=cc[('head','orientation')]['log']['layers'][0];q=np.array([list(v) for v in head['values']]);assert np.max(abs(np.linalg.norm(q,axis=1)-1))<1e-5;steps=(R.from_quat(q[:-1]).inv()*R.from_quat(q[1:])).magnitude();originalq=np.array([list(v) for v in sc[('head','orientation')]['log']['layers'][0]['values']]);native_steps=(R.from_quat(originalq[:-1]).inv()*R.from_quat(originalq[1:])).magnitude();assert np.all(steps<np.maximum(math.radians(15),native_steps+math.radians(.25)))
 assert str(head['times'])==str(sc[('head','orientation')]['log']['layers'][0]['times'])
 rows.append({'clip':row['name'],'frames':after['m_nNumFrames'],'seconds':after['m_flDuration'],'only_head_orientation_changed':True,'maximum_head_step_degrees':float(np.degrees(max(steps)))})
owned={f.relative_to(PAYLOAD).as_posix() for f in PAYLOAD.rglob('*') if f.is_file()};base={f.relative_to(BASE).as_posix() for f in BASE.rglob('*') if f.is_file()};assert owned==base and len(owned)==2158
changed={n for n in owned if (PAYLOAD/n).read_bytes()!=(BASE/n).read_bytes()};assert changed=={r['override']+'_c' for r in p['clips']}
for n in changed:assert (PAYLOAD/n).read_bytes()==(GAME/n).read_bytes()
pose=json.loads((ROOT/'reports/v26_pose_review.json').read_text());assert pose['passed'];report={'passed':True,'compiled_resources':len(owned),'unchanged_test25_resources':len(owned-changed),'changed_or_added_resources':sorted(changed),'all_character_models_materials_textures_physics_and_voices_byte_identical_test25':True,'book_native_driver_flags_orbit_helper_and_movement_unchanged':True,'neck_translation_length_and_all_non_head_tracks_unchanged':True,'sampling_skeleton_graphs_root_motion_events_sync_and_timing_preserved':True,'head_clips':rows,'live_game_tested':False}
(ROOT/'reports/v26_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT AUDIT PASSED; only 2 head-orientation clip edits;',len(owned-changed),'unchanged resources')
