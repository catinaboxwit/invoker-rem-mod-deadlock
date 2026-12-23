"""Verify and render gaze from the actual compiled Test.26 idle poses."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'scripts/review_book_flex_v25.py').read_text().split("suffix='checks=[]'")[0].replace("'v25_open_book'","'v26_open_book'").replace("'v25_named_open_book'","'v26_named_open_book'");exec(source,globals())
from v23_native import dm,channels,sample
gaze=json.loads((ROOT/'config/v26_book_gaze.json').read_text());eye=Vector(gaze['eye_origin_head_local_m']);forward=Vector(gaze['head_forward_local']);old=json.loads((ROOT/'config/runtime_v25_plan.json').read_text());checks=[]
def center():
 ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();acc=Vector();area=0.
 for p in m.polygons:
  if book.material_slots[p.material_index].material.name!='invoker_kid_book':continue
  for i in range(1,len(p.vertices)-1):
   a,b,c=[ev.matrix_world@m.vertices[j].co for j in (p.vertices[0],p.vertices[i],p.vertices[i+1])];w=(b-a).cross(c-a).length/2;acc+=(a+b+c)*(w/3);area+=w
 ev.to_mesh_clear();return acc/area
for row in old['clips']:
 rig.animation_data.action,rig.animation_data.action_slot=actions[row['name']];sc=channels(dm.load(str(Path(old['content'])/row['dmx'])));records=[]
 for frame in range(39):
  scene.frame_set(frame);apply();h=native_pose('head');p=native_pose('neck_0');rot=h.to_quaternion();target=center();direction=(target-(h.translation+rot@eye)).normalized();error=math.degrees((rot@forward).angle(direction));oldquat=sample(sc[('head','orientation')],frame/30);oldrot=p.to_quaternion()@Quaternion((oldquat[3],*oldquat[:3]));old_direction=(target-(h.translation+oldrot@eye)).normalized();before=math.degrees((oldrot@forward).angle(old_direction));delta=oldrot.rotation_difference(rot).angle;delta=min(delta,2*math.pi-delta)
  records.append({'frame':frame,'gaze_error_degrees':error,'before_error_degrees':before,'head_rotation_change_degrees':math.degrees(delta),'book_center_world_m':list(target),'head_neck_distance_m':(h.translation-p.translation).length})
 full=records if row['name']=='out_of_combat_stand_idle' else records[36:];assert max(r['gaze_error_degrees'] for r in full)<1.,row['name'];assert min(r['before_error_degrees']-r['gaze_error_degrees'] for r in full)>5.
 if row['name']=='weapon_to_occ_idle':assert max(r['head_rotation_change_degrees'] for r in records[:25])<.25
 else:assert (Vector(records[0]['book_center_world_m'])-Vector(records[-1]['book_center_world_m'])).length<.002
 checks.append({'clip':row['name'],'samples':records})
report={'passed':True,'evaluation':'Compiled idle skeletal poses and reconstructed native book driver, with the unchanged neck constraints. Eye position is a geometry-based approximation.','head_turn_starts_seconds':.8,'full_gaze_seconds':1.2,'clips':checks,'live_game_tested':False,'full_game_graph_or_physics_executed':False};(ROOT/'reports/v26_pose_review.json').write_text(json.dumps(report,indent=2));print('COMPILED GAZE CHECKS PASSED',flush=True)
cam=bpy.data.objects.new('Gaze26',bpy.data.cameras.new('Gaze26'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 l=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(l);l.location=Vector((0,0,.8))+Vector(offset);l.rotation_euler=(Vector((0,0,.8))-l.location).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=850;scene.render.resolution_y=850;scene.render.resolution_percentage=100
for frame,offset,label,scale in [(0,(2.6,-4.2,2.3),'front',2.1),(0,(3,-1,1.1),'side',1.25),(19,(1.6,-3,2),'loop',1.5)]:
 rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle'];scene.frame_set(frame);apply();focus=Vector((.12,-.08,.93));cam.location=focus+Vector(offset);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;scene.render.filepath=str(ROOT/'assets/rigged/previews'/('v26_book_gaze_'+label+'.png'));bpy.ops.render.render(write_still=True)
print('GAZE PREVIEWS SAVED',flush=True)
