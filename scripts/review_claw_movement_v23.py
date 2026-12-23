"""Sample compiled locomotion and reconstruct compiled finger constraints for visual QA."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
ROOT=Path(__file__).resolve().parents[1]
code=(ROOT/'scripts/review_garments_neck_v21.py').read_text().split('samples=[]')[0].replace('v21_garments_neck.gltf','v23_claw_motion.gltf').replace('v21_garments_neck_review.gltf','v23_claw_motion_review.gltf');exec(code,globals())
reference=json.loads((ROOT/'config/v23_persona_reference.json').read_text());compiled=json.loads((ROOT/'reports/v23_model.json').read_text());sys_path=str(ROOT/'scripts');import sys;sys.path.insert(0,sys_path);from runtime_common import parse_kv3
constraints=parse_kv3(compiled['m_modelInfo']['m_keyValueText'])['BoneConstraintList'][-16:];offsets={name:Quaternion((q[3],q[0],q[1],q[2])) for name,c in zip(reference['mapping'].values(),constraints) for q in [c['m_targets'][0]['m_qOffset']]}
def claw():
 hand=native_pose('hand_R').to_quaternion()
 for name,q in offsets.items():
  m=(hand@q).to_matrix().to_4x4();m.translation=native_pose('hand_R')@Vector([v*.0254 for v in reference['finger_positions_relative_hand_source'][name]]);rig.pose.bones[name].matrix=rig.matrix_world.inverted()@m@native_rest[name].inverted()@display_rest[name];bpy.context.view_layer.update()
body=next(o for o in meshes if any(s.material and s.material.name=='invoker_kid_body' for s in o.material_slots))
tips=[reference['mapping'][f'finger_{f}_2_R'] for f in ('thumb','index','middle','ring','pinky')];samples=[];baseline=None;run_motion={};previous=None
for action_name in ('weapon_stand_idle','weapon_run_n','weapon_run_e','weapon_run_s','ability_run_n','item_run_n','shoot_idle'):
 action,slot=actions[action_name];rig.animation_data.action=action;rig.animation_data.action_slot=slot;first,last=action.frame_range;points=[];mats=[]
 for f in [first+i*(last-first)/36 for i in range(37)]:
  scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update();constrain();claw();hand=native_pose('hand_R');tippos=[hand.inverted()@native_pose(n).translation for n in tips];gap=min((a-b).length for i,a in enumerate(tippos) for b in tippos[i+1:]);assert gap>.005,(action_name,gap)
  for n in offsets:
   q=(hand.to_quaternion().inverted()@native_pose(n).to_quaternion());error=2*math.acos(min(1.,abs(q.normalized().dot(offsets[n].normalized()))));assert error<.002,(action_name,n,error)
  points.append(rig.matrix_world@rig.pose.bones['head'].head);mats.append({n:rig.pose.bones[n].matrix.copy() for n in ('spine_2','arm_upper_R','hand_R','ankle_L','ankle_R')})
 samples.append({'clip':action_name,'samples':37,'minimum_distal_joint_separation_m':gap,'maximum_adjacent_head_step_m':max((a-b).length for a,b in zip(points,points[1:]))})
 run_motion[action_name]={'upper_arm_rotation_range_radians':max(mats[0]['arm_upper_R'].to_quaternion().rotation_difference(m['arm_upper_R'].to_quaternion()).angle for m in mats),'head_motion_span_m':max((p-points[0]).length for p in points)}
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);bpy.context.view_layer.update();constrain();claw()
orbconfig=json.loads((ROOT/'config/v22_orbit_fx.json').read_text());orbcenter=native_pose('hand_R')@Vector([x*.0254 for x in orbconfig['hand_attachment_offset_source']]);graph=bpy.context.evaluated_depsgraph_get();ev=body.evaluated_get(graph);em=ev.to_mesh();groups={g.index for g in body.vertex_groups if g.name=='hand_R' or g.name.startswith('iv_hand23_')};handids=[v.index for v in body.data.vertices if any(a.group in groups and a.weight>.15 for a in v.groups)];orbclearance=min((ev.matrix_world@em.vertices[i].co-orbcenter).length for i in handids)-orbconfig['orbit_radius_m']-.04;ev.to_mesh_clear();assert orbclearance>.01,orbclearance
report={'passed':True,'compiled_claw_constraints_reconstructed':16,'finger_pose_preserved_relative_to_palm':True,'all_five_distal_finger_joints_separated':True,'idle_orbit_swept_sphere_hand_gap_m':orbclearance,'sampled_poses':samples,'movement_ranges':run_motion,'native_game_graph_or_physics_executed':False}
(ROOT/'reports/v23_pose_review.json').write_text(json.dumps(report,indent=2));print('CLAW/POSE REVIEW PASSED',len(samples)*37,'poses',flush=True)
scene.frame_set(0);rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];bpy.context.view_layer.update();constrain();claw();hand=native_pose('hand_R');focus=hand.translation+hand.to_3x3()@Vector((-.025,0,0))
camera=bpy.data.objects.new('ClawReviewCamera',bpy.data.cameras.new('ClawReviewCamera'));scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),400),('fill',(-3,-1,2),350),('rim',(0,3,3),400)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=focus+Vector(offset);light.rotation_euler=(focus-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=800;scene.render.resolution_y=800;scene.render.resolution_percentage=100
def render(name,focus,offset,scale):
 camera.location=focus+Vector(offset);camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale;scene.render.filepath=str(ROOT/'assets/rigged/previews'/name);bpy.ops.render.render(write_still=True)
render('v23_claw_front.png',focus,(2,-4,2),.36);render('v23_claw_back.png',focus,(-2,4,2),.36)
for f in (0,4,9,14):
 rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_run_n'];scene.frame_set(f);bpy.context.view_layer.update();constrain();claw();render(f'v23_run_{f:02}.png',Vector((0,0,.72)),(2.6,-4.2,2.3),1.95)
print('RENDERED COMPILED CLIPPING/POSE REVIEW; no native cloth or game graph.',flush=True)
