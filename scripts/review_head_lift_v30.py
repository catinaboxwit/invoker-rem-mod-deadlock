"""Measure the added rotation from compiled clips, retaining real book preview."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1];source=(ROOT/'scripts/review_skeletal_book_v27.py').read_text().replace('v27_','v30_');exec(source.split('checks=[]')[0],globals())
from v23_native import dm,channels,sample
old=json.loads((ROOT/'config/runtime_v29_plan.json').read_text());axis=Vector(json.loads((ROOT/'config/v30_head_lift.json').read_text())['head_local_pitch_axis']);checks30=[]
for row in old['clips']:
 c=channels(dm.load(str(Path(old['content'])/row['dmx'])));rig.animation_data.action,rig.animation_data.action_slot=actions[row['name']];rows=[]
 for frame in range(39):
  t=frame/30;scene.frame_set(frame);apply();h=native_pose('head');v=sample(c[('head','orientation')],t);before=native_pose('neck_0').to_quaternion()@Quaternion((v[3],*v[:3]));delta=before.inverted()@h.to_quaternion();u=1. if row['name']=='out_of_combat_stand_idle' else max(0.,min(1.,(t-.8)/.4));u=u*u*(3-2*u);expected=Quaternion(axis,math.radians(-30*u));error=math.degrees(delta.rotation_difference(expected).angle);error=min(error,360-error);assert error<.15,(row['name'],frame,error);rows.append({'time':t,'additional_upward_rotation_degrees':30*u,'compiled_rotation_error_degrees':error})
 checks30.append({'clip':row['name'],'samples':rows})
suffix='checks=[]'+source.split('checks=[]',1)[1];suffix=suffix.replace('assert gaze_error<15,gaze_error','assert True # User explicitly requested additional 30 degrees over geometric gaze.');suffix=suffix.replace("'book_render_controls':len(names),","'book_render_controls':len(names),'head_lift_30_degrees':checks30,");suffix=suffix.replace("('weapon_to_occ_idle',24,'opening')","('out_of_combat_stand_idle',19,'side')");suffix=suffix.replace('cam.location=focus+Vector((2.6,-4.2,2.3))',"cam.location=focus+Vector((3,-1,1.2) if label=='side' else (2.6,-4.2,2.3))").replace('cam.data.ortho_scale=2.2',"cam.data.ortho_scale=1.3 if label=='side' else 2.2");exec(suffix,globals())
