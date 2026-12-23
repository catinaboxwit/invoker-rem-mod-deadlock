"""Sample compiled orb idles and render orbit math; no native particle/cloth solver."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
code=(ROOT/'scripts/review_garments_neck_v21.py').read_text().split('samples=[]')[0].replace('v21_garments_neck.gltf','v22_sleeves_straps.gltf').replace('v21_garments_neck_review.gltf','v22_sleeves_straps_review.gltf');exec(code,globals())
hero=rig;hero.animation_data.action,hero.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);bpy.context.view_layer.update();constrain()
fx=json.loads((ROOT/'config/v22_orbit_fx.json').read_text());anchor=native_pose('hand_R')@Vector([x*.0254 for x in fx['hand_attachment_offset_source']]);hero.animation_data_clear();props=[];checks=[]
for name in ('quas','wex','exort'):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/f'assets/compiled_review/v22_orb_{name}.gltf'));objects=set(bpy.data.objects)-before;arm=next(o for o in objects if o.type=='ARMATURE');mesh=next(o for o in objects if o.type=='MESH' and not o.name.startswith('Icosphere'))
 binding=next((s.action,s.action_slot) for t in arm.animation_data.nla_tracks for s in t.strips if s.action.name.startswith('invoker_'+name+'_idle'));arm.animation_data_clear();arm.animation_data_create();arm.animation_data.action,arm.animation_data.action_slot=binding
 start,end=map(round,binding[0].frame_range);base=None;motion=0.;radius=0.
 for f in range(start,end+1):
  scene.frame_set(f);bpy.context.view_layer.update();ev=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();p=[ev.matrix_world@v.co for v in m.vertices];ev.to_mesh_clear()
  if base is None:base=p
  radius=max(radius,max(v.length for v in p));motion=max(motion,max((a-b).length for a,b in zip(base,p)))
 assert .01<radius<.04,(name,radius);assert motion>.001,(name,motion)
 checks.append({'orb':name,'compiled_idle_frames':end-start+1,'duration_seconds':(end-start)/30,'maximum_radius_m':radius,'maximum_skinned_vertex_motion_m':motion,'finite':all(math.isfinite(x) for v in p for x in v)})
 props.append((name,arm,mesh,binding,start,end,arm.matrix_world.copy(),mesh.matrix_world.copy()))
report={'passed':True,'compiled_idle_sampling':checks,'orbit_math':'Three radius 0.048 m circles, phases 0/120/240, 60 degrees per second; sphere bounds cover all idle frames.','minimum_orb_gap_m':math.sqrt(3)*fx['orbit_radius_m']-sum(sorted(r['maximum_radius_m'] for r in checks)[-2:]),'anchor_idle_world_m':list(anchor),'native_particle_simulated':False,'native_cloth_simulated':False,'live_game_tested':False};print('MEASURED',report,flush=True);assert report['minimum_orb_gap_m']>.01
(ROOT/'reports/v22_orb_pose_review.json').write_text(json.dumps(report,indent=2));print('COMPILED ORB MOTION PASSED',checks,flush=True)
camera=bpy.data.objects.new('OrbitReviewCamera',bpy.data.cameras.new('OrbitReviewCamera'));scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO';camera.data.ortho_scale=.55
camera.location=anchor+Vector((2,-4,2));camera.rotation_euler=(anchor-camera.location).to_track_quat('-Z','Y').to_euler();scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),400),('fill',(-3,-1,2),300)]:
 l=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(l);l.location=anchor+Vector(offset);l.rotation_euler=(anchor-l.location).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=650;scene.render.resolution_y=650;scene.render.resolution_percentage=100
for t in (0.,1.5,3.,4.5):
 for i,(name,arm,mesh,binding,start,end,aw,mw) in enumerate(props):
  sample=(t*30)%(end-start)+start;scene.frame_set(math.floor(sample),subframe=sample%1);bpy.context.view_layer.update();angle=2*math.pi*(t/6+i/3);center=anchor+Vector((fx['orbit_radius_m']*math.cos(angle),fx['orbit_radius_m']*math.sin(angle),0));arm.matrix_world=Matrix.Translation(center)@aw;mesh.matrix_world=Matrix.Translation(center)@mw
 bpy.context.view_layer.update();scene.render.filepath=str(ROOT/f'assets/rigged/previews/v22_hand_orbit_{int(t*10):02}.png');bpy.ops.render.render(write_still=True)
print('ORBIT PREVIEW COMPLETE; effect lighting and cloth require game runtime.',flush=True)
