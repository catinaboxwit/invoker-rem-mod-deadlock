"""Layout review: authored hero/book pose plus actual compiled helper clips."""
import bpy,json
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];scene=bpy.context.scene;rig=bpy.data.objects['Rem_Rig'];collection=bpy.data.collections['Invoker on Rem']
for o in scene.objects:
 if o.type=='MESH':o.hide_render=o.name not in collection.objects
rig.data.pose_position='POSE';rig.animation_data_clear();rig.animation_data_create();a=bpy.data.actions['Invoker_Idle_Claw_Orbs'];rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0]
scene.render.fps=30;scene.frame_set(0)
for p in rig.pose.bones:
 if p.name.startswith(('iv_tail_','iv_drag_','iv_guard_')):p.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
# Use the compiled prop materials for the layout review as well; the old
# authoring orb materials in this saved scene have incomplete preview nodes.
before_materials=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/compiled_review/v18_book_hero.gltf'))
material_objects=set(bpy.data.objects)-before_materials
native_materials={slot.material.name.split('.')[0]:slot.material for o in material_objects if o.type=='MESH' for slot in o.material_slots if slot.material}
for name in ('Held_Orb_Quas','Held_Orb_Wex','Held_Orb_Exort','Large_Bookmark_Grip'):
 o=bpy.data.objects[name];key='invoker_bookmark' if name=='Large_Bookmark_Grip' else 'invoker_sprite_'+name.split('_')[-1].lower()
 o.data.materials.clear();o.data.materials.append(native_materials[key])
for o in material_objects:bpy.data.objects.remove(o,do_unlink=True)
doc=json.loads((ROOT/'assets/compiled_review/v18_dragon_helper.gltf').read_text())
for a in doc['animations']:a['name']=a['name'].split('/')[-1]
short=ROOT/'assets/compiled_review/v18_dragon_helper_short.gltf';short.write_text(json.dumps(doc));before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(short));objs=set(bpy.data.objects)-before
helper=next(o for o in objs if o.type=='ARMATURE');bindings={s.action.name:(s.action,s.action_slot) for t in helper.animation_data.nla_tracks for s in t.strips};helper.animation_data_clear();helper.animation_data_create();helper.animation_data.action,helper.animation_data.action_slot=bindings['dragon_idle']
for o in objs:
 if o.parent not in objs:o.matrix_world=Matrix.Translation(Vector((-.65,-.02,.0)))@o.matrix_world
 if o.type=='MESH':o.hide_render=o.name.startswith('Icosphere')
scene.frame_set(0);bpy.context.view_layer.update()
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.render.resolution_x=1000;scene.render.resolution_y=850;scene.render.resolution_percentage=100
scene.world.color=(.15,.15,.15);target=Vector((0,0,.68));camera=scene.camera
camera.location=target+Vector((2.6,-4.2,2.3));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=2.05
scene.render.filepath=str(ROOT/'assets/rigged/previews/v18_book_orbs_dragon_helper.png');bpy.ops.render.render(write_still=True)
# Separate compiled helper action previews for visible idle/walk pose review.
for o in scene.objects:
 if o.type=='MESH':o.hide_render=o not in objs or o.name.startswith('Icosphere')
target=Vector((-.65,0,.23));camera.location=target+Vector((1.4,-2,1.0));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=.85
scene.render.resolution_x=600;scene.render.resolution_y=600
for kind,frame in [('dragon_idle',45),('dragon_run',15),('dragon_run',35)]:
 helper.animation_data.action,helper.animation_data.action_slot=bindings[kind];scene.frame_set(frame);bpy.context.view_layer.update()
 scene.render.filepath=str(ROOT/f'assets/rigged/previews/v18_helper_{kind}_{frame:02}.png');bpy.ops.render.render(write_still=True)
print('V18 REVIEW COMPLETE: authored layout and compiled helper poses; native physics/game graph not executed.')
