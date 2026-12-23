"""Verify compiled eye aim, head lift, hand anchor and existing book skin."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1];source=(ROOT/'scripts/review_skeletal_book_v27.py').read_text().replace('v27_','v29_');exec(source.split('checks=[]')[0],globals())
from v23_native import dm,channels,sample
eye=json.loads((ROOT/'config/v29_eye_frame.json').read_text());eye_local=Vector(eye['eye_center_head_local_m']);eye_forward=Vector(eye['forward_head_local']);p=json.loads((ROOT/'config/runtime_v29_plan.json').read_text());prior=json.loads((ROOT/'config/runtime_v28_plan.json').read_text());prior_clip=next(r for r in prior['clips'] if r['name']=='out_of_combat_stand_idle');oldc=channels(dm.load(str(Path(prior['content'])/prior_clip['dmx'])));rows=[]
def page_center():
 ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();total=Vector();area=0.
 for poly in m.polygons:
  if book.material_slots[poly.material_index].material.name!='invoker_kid_book':continue
  for j in range(1,len(poly.vertices)-1):
   a,b,c=[ev.matrix_world@m.vertices[k].co for k in (poly.vertices[0],poly.vertices[j],poly.vertices[j+1])];w=(b-a).cross(c-a).length/2;total+=(a+b+c)*(w/3);area+=w
 ev.to_mesh_clear();return total/area
rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle']
for frame in range(39):
 scene.frame_set(frame);apply();h=native_pose('head');target=page_center();f=h.to_quaternion()@eye_forward;direction=(target-(h@eye_local)).normalized();error=math.degrees(f.angle(direction));assert error<.2,(frame,error);v=sample(oldc[('head','orientation')],frame/30);oldrot=native_pose('neck_0').to_quaternion()@Quaternion((v[3],*v[:3]));bf=h.to_quaternion()@Vector((0,1,0));of=oldrot@Vector((0,1,0));pitch=lambda x:math.degrees(math.atan2(-x.z,math.hypot(x.x,x.y)));lift=pitch(of)-pitch(bf);assert lift>5.;rows.append({'frame':frame,'eye_gaze_error_degrees':error,'head_lift_from_test28_degrees':lift,'head_downward_pitch_degrees':pitch(bf)})
detail={'maximum_eye_gaze_error_degrees':max(r['eye_gaze_error_degrees'] for r in rows),'minimum_head_lift_from_test28_degrees':min(r['head_lift_from_test28_degrees'] for r in rows),'samples':rows}
# Retain all prior book timing and real skin displacement checks. Replace the old
# guessed head +Y gaze check with the actual eye frame above.
suffix='checks=[]'+source.split('checks=[]',1)[1];suffix=suffix.replace('assert gaze_error<15,gaze_error','assert detail[\'maximum_eye_gaze_error_degrees\']<.2');suffix=suffix.replace("'book_render_controls':len(names),","'book_render_controls':len(names),'eye_gaze':detail,");suffix=suffix.replace("('weapon_to_occ_idle',24,'opening')","('out_of_combat_stand_idle',19,'side')");suffix=suffix.replace('cam.location=focus+Vector((2.6,-4.2,2.3))',"cam.location=focus+Vector((3,-1,1.2) if label=='side' else (2.6,-4.2,2.3))").replace('cam.data.ortho_scale=2.2',"cam.data.ortho_scale=1.3 if label=='side' else 2.2");exec(suffix,globals())
