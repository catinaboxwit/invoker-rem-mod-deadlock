"""Matched stock-melee skinning comparison; does not simulate runtime cloth."""
import bpy,json,sys,runpy
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
baseline='--old' in sys.argv
if baseline:
    rig=bpy.data.objects['Rem_Rig'];dragon=bpy.data.objects['Forged_Dragon_Pillow']
else:
    sys.argv.append('--no-render');state=runpy.run_path(str(ROOT/'scripts/render_runtime_review.py'))
    rig=state['rig'];dragon=None
old=json.loads((ROOT/'reports/old_dragon_deformation.json').read_text())
worst=max(old['poses'],key=lambda p:p['maximum_edge_ratio'])
action=bpy.data.actions[worst['action']].copy()
for curve in list(action.layers[0].strips[0].channelbag(action.slots[0]).fcurves):
    if 'balloon_attach' in curve.data_path:action.layers[0].strips[0].channelbag(action.slots[0]).fcurves.remove(curve)
rig.animation_data_clear()
for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
bpy.context.scene.frame_set(worst['frame']);bpy.context.view_layer.update()
rig.pose.bones['balloon_attach'].matrix=rig.pose.bones['hand_R'].matrix.copy()
bpy.context.view_layer.update()
if baseline:
    evaluated=dragon.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
    points=[evaluated.matrix_world@v.co for v in mesh.vertices];evaluated.to_mesh_clear()
else:
    compiled=state['compiled'];slot=next(i for i,s in enumerate(compiled.material_slots) if 'invoker_trainer_dragon' in s.name)
    evaluated=compiled.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
    ids={i for p in mesh.polygons if p.material_index==slot for i in p.vertices}
    points=[evaluated.matrix_world@mesh.vertices[i].co for i in ids];evaluated.to_mesh_clear()
hand=rig.matrix_world@rig.pose.bones['hand_L'].head
points.append(hand)
low=Vector([min(p[i] for p in points) for i in range(3)]);high=Vector([max(p[i] for p in points) for i in range(3)])
center=hand+Vector((.2,0,.1))
camera=bpy.data.objects['Review camera'];camera.location=center+Vector((2.6,-4,1.1))
camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=1.4
scene=bpy.context.scene;scene.camera=camera;scene.render.resolution_x=900;scene.render.resolution_y=900;scene.cycles.samples=28
scene.render.filepath=str(ROOT/'assets/rigged/previews'/('dragon_melee_before.png' if baseline else 'dragon_melee_after.png'))
bpy.ops.render.render(write_still=True)
print('MATCHED MELEE SKINNING REVIEW',worst['action'],worst['frame'],'old' if baseline else 'compiled new',flush=True)
