"""Compare compiled page skin in head space against the working Test.30 pose."""
import bpy,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];baseline='--baseline' in sys.argv;tag='v30_' if baseline else 'v33_';exec((ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0].replace('v27_',tag),globals());rows=[]
for clip,frame in [('out_of_combat_stand_idle',0),('out_of_combat_stand_idle',19),('out_of_combat_stand_idle',38),('weapon_to_occ_idle',34),('weapon_to_occ_idle',38)]:
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply();points3=geometry();invhead=np.array(native_pose('head').inverted());local=points3@invhead[:3,:3].T+invhead[:3,3];rows.append({'clip':clip,'frame':frame,'points_head_local_m':local.tolist()})
if baseline:
 (ROOT/'reports/v33_reading_baseline.json').write_text(json.dumps(rows));print('SAVED compiled baseline reading skin',flush=True)
else:
 old=json.loads((ROOT/'reports/v33_reading_baseline.json').read_text());checks=[]
 for a,b in zip(old,rows):
  assert (a['clip'],a['frame'])==(b['clip'],b['frame']);error=float(np.max(np.linalg.norm(np.array(a['points_head_local_m'])-b['points_head_local_m'],axis=1)));assert error<.003,(a['clip'],a['frame'],error);checks.append({'clip':a['clip'],'frame':a['frame'],'maximum_page_skin_head_space_difference_m':error})
 (ROOT/'reports/v33_reading_preservation.json').write_text(json.dumps({'passed':True,'reference':'Working Test.30 compiled page skin and head orientation','samples':checks},indent=2));print('COMPILED READING PRESERVATION PASSED',max(r['maximum_page_skin_head_space_difference_m'] for r in checks),flush=True)
