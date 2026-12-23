"""Native clip contracts and full payload regression audit for posture test.33."""
import json,subprocess
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from v23_native import dm,channels,R,sample
from inspect_secondary_motion import read
from audit_installed_animation import entries,read_entry
p=json.loads((ROOT/'config/runtime_v33_plan.json').read_text());post=json.loads((ROOT/'config/v33_posture.json').read_text());PAYLOAD=ROOT/'staging/v33_compiled';BASE=ROOT/p['base'];native=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk');idx=entries(native);reports=[]
for row,auth in zip(p['clips'],post['clips']):
 name=row['override']+'_c';source=BASE/name
 if not source.exists():
  source=ROOT/'assets/v33_reference'/name;source.parent.mkdir(parents=True,exist_ok=True);source.write_bytes(read_entry(native,idx[name]))
 a=read(source,'DATA');b=read(PAYLOAD/name,'DATA')
 for k in ('m_nNumFrames','m_bIsAdditive','m_skeleton','m_syncTrack','m_rootMotion','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices','m_floatChannelData','m_secondaryAnimations'):assert a[k]==b[k],(row['name'],k)
 assert abs(a['m_flDuration']-b['m_flDuration'])<.0001,(row['name'],'duration',a['m_flDuration'],b['m_flDuration']);assert not b['m_bIsAdditive'];original=channels(dm.load(row['source_dmx']));current=channels(dm.load(str(Path(p['content'])/row['dmx'])));assert set(original)==set(current);allowed=set(auth['modified_bones'])
 for key in original:
  if key[0] not in allowed:assert str(original[key]['log']['layers'][0])==str(current[key]['log']['layers'][0]),(row['name'],key)
  if key[1]=='position' and isinstance(key[0],str) and key[0].startswith(('leg_upper_','leg_lower_','ankle_','ball_')):
   assert str(original[key]['log']['layers'][0])==str(current[key]['log']['layers'][0]),(row['name'],key,'limb translation changed')
 peaks={};budgets={}
 for side in ('L','R'):
  grid=sorted({float(t) for n in ['leg_upper_'+side,'leg_lower_'+side,'ankle_'+side] for t in original[n,'orientation']['log']['layers'][0]['times']});total=np.zeros(max(0,len(grid)-1))
  for n in ['leg_upper_'+side,'leg_lower_'+side,'ankle_'+side]:
   rr=R.from_quat([sample(original[n,'orientation'],t) for t in grid]);total+=(rr[:-1].inv()*rr[1:]).magnitude()
  budgets[side]=float(np.max(total)) if len(total) else 0.
 for bone in ['leg_upper_L','leg_lower_L','leg_upper_R','leg_lower_R']:
  q=R.from_quat([list(v) for v in current[(bone,'orientation')]['log']['layers'][0]['values']]);old=R.from_quat([list(v) for v in original[(bone,'orientation')]['log']['layers'][0]['values']]);newpeak=float(np.max((q[:-1].inv()*q[1:]).magnitude()) if len(q)>1 else 0.);oldpeak=float(np.max((old[:-1].inv()*old[1:]).magnitude()) if len(old)>1 else 0.);assert newpeak<max(oldpeak,budgets[bone[-1]])+.3 and (newpeak<3.05 or oldpeak>=3.05),(row['name'],bone,'new discontinuity beyond original complete leg motion',newpeak,oldpeak);peaks[bone]={'new_peak_step_degrees':newpeak*180/np.pi,'original_peak_step_degrees':oldpeak*180/np.pi,'original_complete_leg_step_budget_degrees':budgets[bone[-1]]*180/np.pi}
 assert auth['maximum_toe_path_error_m']<.01,(row['name'],auth['maximum_toe_path_error_m']);reports.append({'clip':row['name'],'frames':b['m_nNumFrames'],'duration':b['m_flDuration'],'toe_path_error_m':auth['maximum_toe_path_error_m'],'adjacent_rotation_steps':peaks})
owned={f.relative_to(PAYLOAD).as_posix() for f in PAYLOAD.rglob('*') if f.is_file()};before={f.relative_to(BASE).as_posix() for f in BASE.rglob('*') if f.is_file()};changed={n for n in owned if n not in before or (PAYLOAD/n).read_bytes()!=(BASE/n).read_bytes()};assert changed=={r['override']+'_c' for r in p['clips']};assert len(owned)==len(before|{r['override']+'_c' for r in p['clips']})
for n in changed:assert (PAYLOAD/n).read_bytes()==(Path(p['game'])/n).read_bytes()
pose=json.loads((ROOT/'reports/v33_pose_review.json').read_text());assert pose['passed'];report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test31_resources':len(owned-changed),'posture_clips':reports,'persona_calf_lengths_m':{s:v['length_lower']*.0254 for s,v in post['legs'].items()},'pelvis_lift_m':post['pelvis_lift_m'],'native_frames_duration_events_sync_root_sampling_contracts_preserved':True,'render_model_skin_bind_skeleton_physics_graphs_voices_effects_and_audio_identical':True,'all_14_additive_clips_and_native_graphs_byte_identical':True,'native_custom_spin_clip_byte_identical_to_working_test31':True,'native_game_graph_and_physics_not_executed':True,'live_game_tested':False};(ROOT/'reports/v33_content_audit.json').write_text(json.dumps(report,indent=2));print('POSTURE CONTENT AUDIT PASSED',len(changed),'clips;',len(owned-changed),'resources identical')
