"""Compiled hand/orb skin, motion and conservative clearance review; no game solver."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0].replace('v27_','v34_'),globals())
hero=rig;hero_actions=dict(actions);hero_meshes=list(meshes);cfg=json.loads((ROOT/'config/v34_hand_orbs.json').read_text());handref=cfg['right_hand'];props=[];orbchecks=[]
for name in ('quas','wex','exort'):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/f'assets/compiled_review/v34_orb_{name}.gltf'));objects=set(bpy.data.objects)-before;arm=next(o for o in objects if o.type=='ARMATURE');mesh=next(o for o in objects if o.type=='MESH' and not o.name.startswith('Icosphere'));binding=next((s.action,s.action_slot) for t in arm.animation_data.nla_tracks for s in t.strips if s.action.name.startswith('invoker_'+name+'_idle'));arm.animation_data_clear();arm.animation_data_create();arm.animation_data.action,arm.animation_data.action_slot=binding;start,end=map(round,binding[0].frame_range);radius=motion=0.;first=None
 for frame in range(start,end+1):
  scene.frame_set(frame);ev=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();p=np.array([list(ev.matrix_world@v.co) for v in m.vertices]);ev.to_mesh_clear();assert np.isfinite(p).all();radius=max(radius,float(np.linalg.norm(p,axis=1).max()));first=p.copy() if first is None else first;motion=max(motion,float(np.linalg.norm(p-first,axis=1).max()))
 old=next(r for r in json.loads((ROOT/'reports/v22_orb_pose_review.json').read_text())['compiled_idle_sampling'] if r['orb']==name);ratio=radius/old['maximum_radius_m'];assert abs(ratio-1.3)<.002,(name,ratio);assert end-start+1==old['compiled_idle_frames'];assert motion>.001
 orbchecks.append({'orb':name,'compiled_frames':end-start+1,'maximum_radius_m':radius,'radius_ratio_to_test33':ratio,'maximum_idle_surface_motion_m':motion});props.append((name,arm,mesh,binding,start,end,arm.matrix_world.copy(),mesh.matrix_world.copy()))
 for obj in objects:obj.hide_render=True
rig=hero;meshes=hero_meshes;actions=hero_actions;body=next(o for o in meshes if any(s.material and s.material.name=='invoker_kid_body' for s in o.material_slots));groups={g.index for g in body.vertex_groups if g.name=='hand_R' or g.name.startswith('iv_hand23_')};handids=[v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in groups)>.15];tips=['iv_hand23_finger_'+f+'_2_R' for f in ('thumb','index','middle','ring','pinky')];hand_samples=[];outer=cfg['orbit_radius_m']+max(r['maximum_radius_m'] for r in orbchecks)
for name,(action,slot) in actions.items():
 rig.animation_data.action,rig.animation_data.action_slot=action,slot;end=round(action.frame_range[1])
 for frame in sorted(set([0,end]+list(range(0,end+1,max(1,end//10))))):
  scene.frame_set(frame);apply();h=native_pose('hand_R');center=h@Vector([v*.0254 for v in handref['orb_attachment_offset_source']]);positions=[native_pose(n).translation for n in tips];separation=min((a-b).length for i,a in enumerate(positions) for b in positions[i+1:]);assert separation>.005,(name,frame,'finger tips overlap',separation)
  ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();points3=np.array([list(ev.matrix_world@m.vertices[i].co) for i in handids]);ev.to_mesh_clear();clearance=float(np.linalg.norm(points3-np.array(center),axis=1).min()-outer);assert clearance>.005,(name,frame,'orb hand clearance',clearance)
  hand_samples.append({'clip':name,'frame':frame,'distal_finger_separation_m':separation,'conservative_orbit_hand_clearance_m':clearance})
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply();h=native_pose('hand_R');up=h.to_quaternion()@Vector(handref['palm_normal_hand_local']);forward=sum((native_pose('iv_hand23_finger_'+f+'_2_R').translation-h.translation for f in ('index','middle','ring','pinky')),Vector())/4;forward.z=0;forward.normalize();assert up.z>.999 and forward.dot(Vector((0,-1,0)))>.995,(up,forward)
gap=math.sqrt(3)*cfg['orbit_radius_m']-sum(sorted(r['maximum_radius_m'] for r in orbchecks)[-2:]);assert gap>.01,gap
report={'passed':True,'compiled_orb_idles':orbchecks,'sampled_hand_poses':hand_samples,'minimum_orbit_surface_gap_m':gap,'minimum_swept_orbit_hand_clearance_m':min(r['conservative_orbit_hand_clearance_m'] for r in hand_samples),'minimum_finger_tip_separation_m':min(r['distal_finger_separation_m'] for r in hand_samples),'default_palm_normal_world':list(up),'default_finger_direction_world':list(forward),'native_particle_graph_and_physics_executed':False,'live_game_tested':False};(ROOT/'reports/v34_pose_review.json').write_text(json.dumps(report,indent=2));print('COMPILED HAND/ORBS PASSED',len(hand_samples),'poses;',gap,'orb gap;',report['minimum_swept_orbit_hand_clearance_m'],'hand clearance',flush=True)
if '--checks-only' in sys.argv:raise SystemExit(0)
# Bake reconstructed model constraints before Blender's render re-evaluation.
for n in ['neck_0','head','hand_R',*reference['mapping'].values(),*names]:
 b=rig.pose.bones[n];b.keyframe_insert('location',frame=0);b.keyframe_insert('rotation_quaternion',frame=0);b.keyframe_insert('scale',frame=0)
rig.animation_data.action=None
anchor=h@Vector([v*.0254 for v in handref['orb_attachment_offset_source']]);cam=bpy.data.objects.new('HandOrbs34',bpy.data.cameras.new('HandOrbs34'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),400),('fill',(-3,-1,2),350),('rim',(0,3,3),400)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=h.translation+Vector(offset);light.rotation_euler=(h.translation-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=850;scene.render.resolution_y=850;scene.render.resolution_percentage=100
for t in (0.,1.5,3.):
 for i,(name,arm,mesh,binding,start,end,aw,mw) in enumerate(props):
  arm.hide_render=False;mesh.hide_render=False;sample=(t*30)%(end-start)+start;scene.frame_set(math.floor(sample),subframe=sample%1);angle=2*math.pi*(t/6+i/3);center=anchor+Vector((cfg['orbit_radius_m']*math.cos(angle),cfg['orbit_radius_m']*math.sin(angle),0));arm.matrix_world=Matrix.Translation(center)@aw;mesh.matrix_world=Matrix.Translation(center)@mw
 focus=h.translation.lerp(anchor,.5);cam.location=focus+Vector((2,-4,3));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.50;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v34_hand_orbit_{int(t*10):02}.png');bpy.ops.render.render(write_still=True)
cam.location=Vector((0,0,.8))+Vector((2.6,-4.2,1.6));cam.rotation_euler=(Vector((0,0,.8))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.1;scene.render.filepath=str(ROOT/'assets/rigged/previews/v34_stand.png');bpy.ops.render.render(write_still=True)
