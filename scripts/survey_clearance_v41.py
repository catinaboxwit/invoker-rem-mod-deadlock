import bpy,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_reading_v36.py').read_text().split('materials=')[0],globals())
records=[]
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_e','weapon_run_s','weapon_run_w','weapon_crouch_idle','weapon_crouch_run_n','crouch_turn_left','ability_stand_idle','ability_run_n','item_run_n','melee_quick_1'):
 if clip not in actions:continue
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];end=round(actions[clip][0].frame_range[1]);rows=[]
 for frame in range(0,end+1,max(1,(end+1)//16)):
  scene.frame_set(frame);z,w,u=apply36();verts=geometry();parent=native_pose('pillow_1');rows.append({'frame':frame,'clock':z,'minimum_book_height_m':float(verts[:,2].min()),'book_parent':np.array(parent).tolist(),'vertices':verts.tolist()})
 records.append({'clip':clip,'samples':rows});print(clip,'min',min(r['minimum_book_height_m'] for r in rows),flush=True)
(ROOT/'reports/v41_book_clearance_survey.json').write_text(json.dumps(records));print('SURVEY DONE',flush=True)
