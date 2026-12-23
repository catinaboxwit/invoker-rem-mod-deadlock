"""Export the thirteen retargeted actions and prepare the saved prototype."""
import runpy
from pathlib import Path
import bpy
from mathutils import Matrix, Vector


def finish():
    root = Path(__file__).resolve().parents[1]
    rig = bpy.data.objects['Rem_Rig']
    rig.animation_data_clear()
    for p in rig.pose.bones:
        p.matrix_basis = Matrix.Identity(4)
    rig.animation_data_create()
    actions = sorted([a for a in bpy.data.actions if a.name.startswith(('Invoker_Run_', 'Invoker_Ranged_'))], key=lambda a:a.name)
    for action in actions:
        track = rig.animation_data.nla_tracks.new()
        track.name = action.name
        strip = track.strips.new(action.name, round(action.frame_range[0]), action)
        strip.action_slot = action.slots[0]
        track.mute = True
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    for o in bpy.data.collections['Invoker on Rem'].objects:
        if o.type == 'MESH':
            o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(filepath=str(root/'assets/rigged/invoker_rem_dragon_animated.glb'),
        export_format='GLB', use_selection=True, export_skins=True, export_animations=True,
        export_animation_mode='ACTIONS', export_force_sampling=True, export_morph_animation=False)
    action = bpy.data.actions['Invoker_Run_01']
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_start = round(action.frame_range[0])
    bpy.context.scene.frame_end = round(action.frame_range[1])
    bpy.context.scene.frame_set(bpy.context.scene.frame_start)
    camera = bpy.data.objects['Review camera']
    camera.location = (2.6, -4, 1.6)
    camera.rotation_euler = (Vector((0, 0.15, 0.72))-camera.location).to_track_quat('-Z','Y').to_euler()
    runpy.run_path(str(root/'scripts/prepare_review_scene.py'))['prepare']()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'assets/rigged/invoker_rem_dragon.blend'))
    print('EXPORTED ANIMATION LIBRARY',len(actions),'new persona clips plus retained Rem reference clips',flush=True)


if __name__ == '__main__':
    finish()
