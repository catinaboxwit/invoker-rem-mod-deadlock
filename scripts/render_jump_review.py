"""Compiled mesh preview with authored poses; engine cloth is not simulated."""
import runpy,bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
state=runpy.run_path(str(ROOT/'scripts/render_runtime_review.py'))
rig,source,scene=state['rig'],state['source'],bpy.context.scene
jump=bpy.data.actions['Invoker_DoubleJump_Tornado'].copy()
orb=bpy.data.actions['Invoker_Runtime_Orb_Loop']
bag=jump.layers[0].strips[0].channelbag(jump.slots[0])
for curve in list(bag.fcurves):
    if any(curve.data_path.startswith('pose.bones["'+name+'"]') for name in state['orb_bones']):bag.fcurves.remove(curve)
for curve in orb.layers[0].strips[0].channelbag(orb.slots[0]).fcurves:
    target=bag.fcurves.new(curve.data_path,index=curve.array_index)
    for point in curve.keyframe_points:
        key=target.keyframe_points.insert(point.co.x,point.co.y)
        key.interpolation=point.interpolation
for arm in (rig,source):
    arm.animation_data.action=jump;arm.animation_data.action_slot=jump.slots[0]
scene.render.resolution_x=600;scene.render.resolution_y=700
for frame in (0,7,14,21,29):
    scene.frame_set(frame)
    root=rig.pose.bones['balloon_attach'];root.rotation_mode='QUATERNION'
    root.matrix=rig.pose.bones['hand_R'].matrix.copy()
    for attribute in ('location','rotation_quaternion','scale'):root.keyframe_insert(attribute,frame=frame)
    scene.frame_set(frame);bpy.context.view_layer.update()
    scene.render.filepath=str(ROOT/f'assets/rigged/previews/runtime_jump_{frame:02}.png')
    bpy.ops.render.render(write_still=True)
print('JUMP REVIEW COMPLETE; authored pose, no engine cloth simulation.',flush=True)
