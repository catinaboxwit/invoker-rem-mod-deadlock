"""Review the actual compiled mesh using the saved authored idle pose."""
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1]
scene=bpy.context.scene
for obj in scene.objects:
    if obj.type=='MESH':obj.hide_render=True
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/compiled_review/invoker_compiled.gltf'))
objects=set(bpy.data.objects)-before
rig=next(o for o in objects if o.type=='ARMATURE')
rig.name='Compiled_Review_Rig'
action=bpy.data.actions['Invoker_Idle_Claw_Orbs']
rig.animation_data_clear()
rig.animation_data_create()
rig.animation_data.action=action
rig.animation_data.action_slot=action.slots[0]
scene.frame_set(0)
scene.render.resolution_x=1000
scene.render.resolution_y=1000
scene.cycles.samples=32
scene.render.filepath=str(ROOT/'assets/rigged/previews/compiled_body_review.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/compiled_review/compiled_body_review.blend'))
print('COMPILED BODY REVIEW SAVED; animation pose supplied by Blender, not a game runtime test.')
