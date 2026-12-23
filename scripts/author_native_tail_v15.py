"""Give the existing round tail a continuous parent chain; keep mesh and weights."""
import bpy,json,sys,math,re
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1]
scene=bpy.context.scene;rig=bpy.data.objects['Rem_Rig']
rig.animation_data_clear();rig.data.pose_position='REST'
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
dragon=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
order=dragon['skin_deform_order'];rest={n:rig.data.bones[n].matrix_local.copy() for n in order}
bpy.ops.object.select_all(action='DESELECT');rig.hide_set(False);rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for i,name in enumerate(order):
    bone=rig.data.edit_bones[name];bone.parent=rig.data.edit_bones[order[i-1] if i else 'hand_L']
    bone.use_connect=False;bone.matrix=rest[name]
bpy.ops.object.mode_set(mode='OBJECT')
assert max(abs(rig.data.bones[n].matrix_local[i][j]-rest[n][i][j]) for n in order for i in range(4) for j in range(4))<1e-6
points=[rig.matrix_world@rig.data.bones[n].head_local for n in order]
report={'render_chain':order,'parents':{n:rig.data.bones[n].parent.name for n in order},
        'points_m':[list(p) for p in points],'segment_lengths_m':[(b-a).length for a,b in zip(points,points[1:])],
        'mesh_and_weights_unchanged':True,'world_bind_frames_unchanged':True,
        'physics_reference':'models/heroes_wip/werewolf/transform/werewolf_transform.vmdl_c'}
(ROOT/'config/v15_native_tail.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v15.blend'))
# The same native export path as v14, without repeating its donor-weight stage.
code=(ROOT/'scripts/author_sleeve_drape_v14.py').read_text().split('# Native export:')[1].split('\n',1)[1].split("(ROOT/'reports/v14_sleeve_authoring.json')")[0]
code=code.replace('staging/v14_sources/','staging/v15_sources/')
exec(code,globals())
(ROOT/'reports/v15_tail_authoring.json').write_text(json.dumps(report,indent=2))
print('NATIVE TAIL CHAIN',len(order),'bones; preserved world rest frames and skin',flush=True)
