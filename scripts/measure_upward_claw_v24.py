"""Choose a forearm-relative wrist roll with the claw opening facing upward."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_claw_movement_v23.py').read_text().split('body=next')[0],globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);bpy.context.view_layer.update();constrain();claw();hand=native_pose('hand_R');arm=native_pose('arm_lower_R');ref=json.loads((ROOT/'config/v23_persona_reference.json').read_text());pts=ref['finger_positions_relative_hand_source']
base={f:Vector(pts[f'iv_hand23_finger_{f}_0_R'])*.0254 for f in ('index','middle','ring','pinky')};tips={f:Vector(pts[f'iv_hand23_finger_{f}_2_R'])*.0254 for f in base};normal=(base['index']-base['pinky']).cross(base['middle']).normalized();curl=sum((tips[f]-base[f] for f in base),Vector())/4
if normal.dot(curl)<0:normal=-normal
worldnormal=hand.to_quaternion()@normal;align=worldnormal.rotation_difference(Vector((0,0,1)));newq=align@hand.to_quaternion();relative=arm.to_quaternion().inverted()@newq
orb=json.loads((ROOT/'config/v22_orbit_fx.json').read_text());center=hand@Vector([x*.0254 for x in orb['hand_attachment_offset_source']]);new=hand.copy();new=newq.to_matrix().to_4x4();new.translation=hand.translation;offset=new.inverted()@center
q=relative;report={'wrist_rotation_relative_forearm_xyzw':[q.x,q.y,q.z,q.w],'palm_normal_hand_local':list(normal),'idle_palm_normal_world_after':list(newq@normal),'idle_mean_finger_curl_height_m':(newq@curl).z,'orb_attachment_offset_source':list(offset*39.37007874015748),'idle_orb_center_world_preserved':True}
(ROOT/'config/v24_upward_claw.json').write_text(json.dumps(report,indent=2));print('UPWARD CLAW',report,flush=True)
