"""Evaluate compiled neck constraints and an upright actor-relative orb frame."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1]
prefix=(ROOT/'scripts/review_reading_v36.py').read_text().split('materials=')[0].replace('v36_','v42_').replace(".replace('v27_','v42_')",".replace('v27_','v42_').replace('v42_open_book.gltf','v42_review_book.gltf')")
exec(prefix,globals());cfg=json.loads((ROOT/'config/v42_facing_neck.json').read_text());neutral=Quaternion((cfg['neck_neutral_quaternion'][3],*cfg['neck_neutral_quaternion'][:3]));neckrows=[]
# Respect native frames and propagate the neck correction through descendants.
def constrain():
 for rule in dyn['neck_constraints']:
  slave,target=rule['children'];name=slave['parent_bone'];current=native_pose(name);parent=native_pose(target['parent_bone'])
  if rule['_class']=='AnimConstraintOrient':
   goal=parent.to_quaternion()@neutral;new=current.to_quaternion().slerp(goal,slave['weight']).to_matrix().to_4x4();new.translation=current.translation;put(name,new)
  else:
   new=current.copy();new.translation=current.translation.lerp(parent@Vector(np.array(target['relative_origin'])*.0254),slave['weight']);put(name,new)
checks=[]
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_e','weapon_run_s','weapon_run_w','out_of_combat_stand_idle','weapon_to_occ_idle','double_jump'):
 if clip not in actions:continue
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];end=round(actions[clip][0].frame_range[1]);rows=[]
 for frame in sorted(set([0,end]+list(range(0,end+1,max(1,(end+1)//12))))):
  scene.frame_set(frame);z,w,u=apply36();n=native_pose('neck_0');s=native_pose('spine_3');h=native_pose('head');q=(s.to_quaternion()@neutral).rotation_difference(n.to_quaternion());angle=min(q.angle,2*math.pi-q.angle)*180/math.pi;length=(h.translation-n.translation).length;assert angle<=25.21,(clip,frame,angle);assert abs(length-np.linalg.norm(cfg['head_fixed_offset_source'])*.0254)<1e-5,(clip,frame,length);left=native_pose('iv_book27_page_l').to_quaternion();right=native_pose('iv_book27_page_r').to_quaternion();a=math.degrees(left.rotation_difference(right).angle);a=min(a,360-a);rows.append({'frame':frame,'neck_deviation_deg':angle,'neck_length_m':length,'book_cover_degrees':a})
 if clip=='out_of_combat_stand_idle':assert min(r['book_cover_degrees'] for r in rows)>130
 checks.append({'clip':clip,'samples':rows})
report={'passed':True,'neck_poses':sum(len(r['samples']) for r in checks),'maximum_neck_deviation_deg':max(s['neck_deviation_deg'] for r in checks for s in r['samples']),'constant_neck_length_m':float(np.linalg.norm(cfg['head_fixed_offset_source'])*.0254),'checks':checks,'native_game_graph_or_particles_executed':False};(ROOT/'reports/v42_pose_review.json').write_text(json.dumps(report,indent=2));print('NECK / BOOK CHECKS PASSED',report['neck_poses'],flush=True)
cam=bpy.data.objects.new('Facing42',bpy.data.cameras.new('Facing42'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for label,off,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(off);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=900;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
for clip,label in [('weapon_stand_idle','stand'),('out_of_combat_stand_idle','reading')]:
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(0);apply36();focus=native_pose('head').translation.copy()
 for name in ['neck_0','head','hand_R','iv_orb36_state',*reference['mapping'].values(),*names]:
  b=rig.pose.bones[name];b.keyframe_insert('location',frame=0);b.keyframe_insert('rotation_quaternion',frame=0);b.keyframe_insert('scale',frame=0)
 scene.frame_set(0);cam.location=focus+Vector((2.6,-4.2,1.0));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.12;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v42_neck_{label}.png');bpy.ops.render.render(write_still=True)
print('PREVIEWS SAVED',flush=True)
