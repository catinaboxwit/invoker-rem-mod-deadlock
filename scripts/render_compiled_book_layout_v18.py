"""Actual compiled main-model idle pose and helper, without native cloth/IK graph."""
import bpy,json
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];scene=bpy.context.scene;scene.render.fps=30
for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
def load(stem):
 p=ROOT/f'assets/compiled_review/{stem}.gltf';d=json.loads(p.read_text())
 for a in d.get('animations',[]):a['name']=a['name'].replace('\\','/').split('/')[-1]
 short=p.with_name(stem+'_native_pose.gltf');short.write_text(json.dumps(d));before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(short));objects=set(bpy.data.objects)-before
 rig=next(o for o in objects if o.type=='ARMATURE');bindings={s.action.name:(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips}
 return objects,rig,bindings
objects,hero,actions=load('v18_book_hero');hero.animation_data_clear();hero.animation_data_create();hero.animation_data.action,hero.animation_data.action_slot=actions['weapon_stand_idle']
objects,helper,actions=load('v18_dragon_helper');helper.animation_data_clear();helper.animation_data_create();helper.animation_data.action,helper.animation_data.action_slot=actions['dragon_idle']
for o in objects:
 if o.parent not in objects:o.matrix_world=Matrix.Translation(Vector((-.65,0,0)))@o.matrix_world
for o in scene.objects:
 if o.type=='MESH':o.hide_render=o.name.startswith('Icosphere')
scene.frame_set(0);bpy.context.view_layer.update()
camera=bpy.data.objects.new('ReviewCamera',bpy.data.cameras.new('ReviewCamera'));scene.collection.objects.link(camera);target=Vector((0,0,.68));camera.location=target+Vector((2.6,-4.2,2.3));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=2.2;scene.camera=camera
scene.world.color=(.2,.2,.2)
for name,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),300),('rim',(0,3,3),500)]:
 l=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(l);l.location=target+Vector(offset);l.rotation_euler=(target-l.location).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.render.resolution_x=1000;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.filepath=str(ROOT/'assets/rigged/previews/v18_compiled_book_layout.png');bpy.ops.render.render(write_still=True)
print('COMPILED IDLE REVIEW COMPLETE; no graph IK or cloth engine executed.')
