"""Validate the saved Blender prototype and its animation bindings."""
import json
import math
from pathlib import Path
import bpy
from mathutils import Matrix

root = Path(__file__).resolve().parents[1]
rig = bpy.data.objects['Rem_Rig']
dragon = bpy.data.objects['Forged_Dragon_Pillow']
original = json.loads((root/'reports/rem.json').read_text())['armatures'][0]
assert {b.name: b.parent.name if b.parent else None for b in rig.data.bones} == {b['name']: b['parent'] for b in original['bones']}
meshes = [o for o in bpy.data.collections['Invoker on Rem'].objects if o.type == 'MESH']
weight_checks = []
for mesh in meshes:
    assert all(g.name in rig.data.bones for g in mesh.vertex_groups)
    for vertex in mesh.data.vertices:
        assignments = [a for a in vertex.groups if a.weight > 0]
        assert 0 < len(assignments) <= 4
        assert abs(sum(a.weight for a in assignments)-1) < 1e-5
    weight_checks.append({'mesh': mesh.name, 'vertices': len(mesh.data.vertices), 'valid': True})
checks = []
for action in sorted([a for a in bpy.data.actions if a.name.startswith(('Invoker_Run_', 'Invoker_Ranged_'))], key=lambda a:a.name):
    rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data_create()
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    start, end = action.frame_range
    frames = sorted(set([round(start), round((start+end)/2), round(end)]))
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        points = []
        for mesh in meshes:
            obj = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
            data = obj.to_mesh()
            values = [obj.matrix_world @ v.co for v in data.vertices]
            assert all(math.isfinite(c) for p in values for c in p)
            if mesh == dragon:
                points = values
            obj.to_mesh_clear()
        checks.append({'action':action.name,'frame':frame,'dragon_min_z':min(p.z for p in points),'finite':True})
assert len([a for a in bpy.data.actions if a.name.startswith('Invoker_Run_')]) == 6
assert len([a for a in bpy.data.actions if a.name.startswith('Invoker_Ranged_')]) == 7
result = {'skeleton_bones':len(rig.data.bones),'hierarchy_matches_original':True,
          'mesh_weights':weight_checks,'animation_samples':checks}
(root/'reports/animation_dragon_validation.json').write_text(json.dumps(result,indent=2))
print('VALIDATED',len(meshes),'meshes',len(checks),'animation samples')
print('DRAGON GROUND RANGE',min(c['dragon_min_z'] for c in checks),max(c['dragon_min_z'] for c in checks))
