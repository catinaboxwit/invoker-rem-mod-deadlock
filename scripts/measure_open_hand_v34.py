"""Relax independent Persona fingers toward their bind pose and face the palm up."""
import bpy,json,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0].replace('v27_','v33_'),globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply()
hand=native_pose('hand_R');arm=native_pose('arm_lower_R');old={}
for name,c in zip(reference['mapping'].values(),fingers):
 t=c['m_targets'][0];m=quat(t['m_qOffset']).to_matrix().to_4x4();m.translation=Vector(t['m_vOffset'])*.0254;old[name]=m
bind={n:native_rest['hand_R'].inverted()@native_rest[n] for n in old};parents={reference['mapping'][s]:p for s,p in reference['parents'].items()};wanted={}
def solve(n):
 if n in wanted:return wanted[n]
 parent=parents[n];a=old[parent] if parent in old else Matrix.Identity(4);b=bind[parent] if parent in bind else Matrix.Identity(4);local=a.inverted()@old[n];rest=b.inverted()@bind[n]
 strength=.55 if 'thumb' in n else .80
 q=local.to_quaternion().slerp(rest.to_quaternion(),strength);m=q.to_matrix().to_4x4();m.translation=local.translation
 wanted[n]=(solve(parent) if parent in old else Matrix.Identity(4))@m;return wanted[n]
for n in old:solve(n)
up=Vector(json.loads((ROOT/'config/v24_upward_claw.json').read_text())['palm_normal_hand_local']).normalized()
forward=sum((wanted['iv_hand23_finger_'+f+'_2_R'].translation for f in ('index','middle','ring','pinky')),Vector())/4;forward=(forward-up*forward.dot(up)).normalized();right=forward.cross(up).normalized();local=Matrix((right,forward,up)).transposed()
# Native Source forward +X becomes review-world -Y after the standard axis fit.
world_up=Vector((0,0,1));world_forward=Vector((0,-1,0));world_right=world_forward.cross(world_up);world=Matrix((world_right,world_forward,world_up)).transposed();rotation=(world@local.transposed()).to_quaternion();relative=arm.to_quaternion().inverted()@rotation
plan=json.loads((ROOT/'config/runtime_v34_plan.json').read_text());md=parse_kv3((Path(plan['content'])/plan['hero_model']).read_text());attachments=next(n for n in md['rootNode']['children'] if n['_class']=='AttachmentList')['children'];attachment=next(n for n in attachments if n['name']=='iv_orb_cluster22');center=hand@Vector(attachment['relative_origin'])*.0254 if False else hand@Vector([v*.0254 for v in attachment['relative_origin']]);new=rotation.to_matrix().to_4x4();new.translation=hand.translation;offset=new.inverted()@center
rows={n:{'rotation_xyzw':list(m.to_quaternion())[1:]+[m.to_quaternion().w],'position_source':list(m.translation/.0254)} for n,m in wanted.items()}
report={'right_hand_only':True,'finger_relaxation_non_thumb':.8,'finger_relaxation_thumb':.55,'wrist_relative_forearm_xyzw':[relative.x,relative.y,relative.z,relative.w],'palm_normal_hand_local':list(up),'default_palm_normal_world':list(rotation@up),'default_finger_direction_world':list(rotation@forward),'finger_frames_relative_hand':rows,'orb_attachment_offset_source':list(offset/.0254),'old_orb_center_world_m':list(center),'native_hand_geometry_bind_and_weights_unchanged':True}
(ROOT/'config/v34_open_hand.json').write_text(json.dumps(report,indent=2));print('OPEN PALM REFERENCE SAVED',report['default_palm_normal_world'],report['default_finger_direction_world'],flush=True)
