"""Bake persona locomotion/ranged gestures onto Rem and prototype a dragon pillow.

Open assets/rigged/invoker_on_rem.blend with Blender before running this script.
The output is a Blender prototype; it does not install animation graph changes.
"""
import json
import math
import runpy
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
REPORTS = ROOT / 'reports'
OUT = ASSETS / 'rigged'
PREVIEWS = OUT / 'previews'
scene = bpy.context.scene
scene.render.fps = 30
rig = bpy.data.objects['Rem_Rig']
rig.animation_data_clear()
for p in rig.pose.bones:
    p.matrix_basis = Matrix.Identity(4)
rig_world = rig.matrix_world.copy()
rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
signature = [(b.name, b.parent.name if b.parent else None, list(sum((list(r) for r in b.matrix_local), [])))
             for b in rig.data.bones]


def import_model(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objects = list(set(bpy.data.objects) - before)
    arm = next(o for o in objects if o.type == 'ARMATURE')
    meshes = [o for o in objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == arm for m in o.modifiers)]
    return arm, meshes, objects


def actions_for(arm):
    result = {}
    if arm.animation_data:
        for track in arm.animation_data.nla_tracks:
            for strip in track.strips:
                result[strip.action.name] = (strip.action, strip.action_slot)
                strip.action.use_fake_user = True
    arm.animation_data_clear()
    return result


def reset(arm):
    arm.animation_data_clear()
    for p in arm.pose.bones:
        p.matrix_basis = Matrix.Identity(4)
    if arm == rig:
        arm.matrix_world = rig_world
    bpy.context.view_layer.update()


def play(arm, binding, frame):
    arm.animation_data_create()
    arm.animation_data.action, arm.animation_data.action_slot = binding
    scene.frame_set(frame)
    bpy.context.view_layer.update()


rem_arm, _, rem_objects = import_model(ASSETS / 'rem/melee_reference/rem_melee.gltf')
rem_actions = actions_for(rem_arm)
carry_binding = next(v for n, v in rem_actions.items() if n.endswith('/weapon_run_n'))
play(rig, carry_binding, round(carry_binding[0].frame_range[0]))
carry_names = {n for n in rest if (
    n in ('clavicle_L', 'arm_upper_L', 'arm_lower_L', 'hand_L', 'attachHand_L')
    or (n.startswith('finger_') and n.endswith('_L')) or n.startswith('pillow_'))}
carry = {n: rig.pose.bones[n].matrix_basis.copy() for n in carry_names}
reset(rig)
for o in rem_objects:
    bpy.data.objects.remove(o, do_unlink=True)

source, _, source_objects = import_model(ASSETS / 'invoker_persona/animation_reference/invoker_animations.gltf')
source_actions = actions_for(source)
source_rest = {b.name: (source.matrix_world @ b.matrix_local).copy() for b in source.data.bones}
common = set(source_rest) & set(rest)
source_rest_rot = {n: m.to_quaternion() for n, m in source_rest.items()}
target_world_rot = {n: (rig_world @ m).to_quaternion() for n, m in rest.items()}
target_inverse_rot = rig_world.to_quaternion().inverted()
root_scale = 0.44

run_sources = ['run_anim', 'run_anim_var1', 'run_anim_var2', 'run_anim_var3', 'run_anim_var4', 'run_anim_var5']
attack_sources = ['attack_anim', 'attack1_cheeky', 'attack2_anim', 'attack3', 'attack4_anim', 'attack5_anim', 'attack6']
library = []
bindings = {}


def ground_drag_pose(pose):
    """Keep the torso of the carried dragon on the floor in the new clips.

    Only the existing pillow bones receive animation; the character skeleton
    and the original Rem melee actions retain their original data.
    """
    grip_rest = rig_world @ rest['pillow_0'].translation
    grip_now = rig_world @ pose['pillow_0'].translation
    body_deform = Matrix.Translation(Vector((grip_now.x - grip_rest.x, grip_now.y - grip_rest.y, 0)))
    grip_deform = rig_world @ pose['pillow_0'] @ (rig_world @ rest['pillow_0']).inverted()
    for name, amount in [('pillow_1', 1 / 3), ('pillow_s_0', 2 / 3), ('pillow_s_1', 1)]:
        world_rest = rig_world @ rest[name]
        rotation = grip_deform.to_quaternion().slerp(Quaternion(), amount) @ world_rest.to_quaternion()
        desired = rotation.to_matrix().to_4x4()
        desired.translation = (grip_deform @ world_rest.translation).lerp(body_deform @ world_rest.translation, amount)
        pose[name] = rig_world.inverted() @ desired


for kind, source_names in [('Run', run_sources), ('Ranged', attack_sources)]:
    for index, source_name in enumerate(source_names, 1):
        source_binding = source_actions[source_name]
        source_action = source_binding[0]
        first, last = [round(v) for v in source_action.frame_range]
        reset(rig)
        reset(source)
        source.animation_data_create()
        source.animation_data.action, source.animation_data.action_slot = source_binding
        action = bpy.data.actions.new(f'Invoker_{kind}_{index:02d}')
        action.use_fake_user = True
        rig.animation_data_create()
        rig.animation_data.action = action
        keyed = (common | carry_names) if kind == 'Run' else {
            n for n in common | carry_names
            if not n.startswith(('leg_', 'ankle_', 'ball_')) and n != 'pelvis'}
        for frame in range(first, last + 1):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            pose = {}
            for b in rig.data.bones:
                name = b.name
                parent = b.parent
                inherited = pose[parent.name] @ rest[parent.name].inverted() @ rest[name] if parent else rest[name].copy()
                if name in carry:
                    basis = carry[name]
                    desired = b.convert_local_to_pose(basis, rest[name],
                        parent_matrix=pose[parent.name] if parent else Matrix.Identity(4),
                        parent_matrix_local=rest[parent.name] if parent else Matrix.Identity(4))
                elif name in common and name in keyed:
                    delta = (source.matrix_world @ source.pose.bones[name].matrix).to_quaternion() @ source_rest_rot[name].inverted()
                    rotation = target_inverse_rot @ delta @ target_world_rot[name]
                    desired = rotation.to_matrix().to_4x4()
                    desired.translation = inherited.translation
                    if name == 'pelvis':
                        displacement = source.matrix_world @ source.pose.bones[name].head - source_rest[name].translation
                        desired.translation += rig_world.inverted().to_3x3() @ (displacement * root_scale)
                    basis = b.convert_local_to_pose(desired, rest[name],
                        parent_matrix=pose[parent.name] if parent else Matrix.Identity(4),
                        parent_matrix_local=rest[parent.name] if parent else Matrix.Identity(4), invert=True)
                else:
                    desired = inherited
                    basis = Matrix.Identity(4)
                pose[name] = desired
                p = rig.pose.bones[name]
                p.rotation_mode = 'QUATERNION'
                p.matrix_basis = basis
            ground_drag_pose(pose)
            for name in keyed:
                p = rig.pose.bones[name]
                b = p.bone
                parent = b.parent
                p.matrix_basis = b.convert_local_to_pose(pose[name], rest[name],
                    parent_matrix=pose[parent.name] if parent else Matrix.Identity(4),
                    parent_matrix_local=rest[parent.name] if parent else Matrix.Identity(4), invert=True)
                p.keyframe_insert('rotation_quaternion', frame=frame, group=name)
                if name == 'pelvis' or name.startswith('pillow_'):
                    p.keyframe_insert('location', frame=frame, group=name)
            bpy.context.view_layer.update()
        bindings[action.name] = (action, rig.animation_data.action_slot)
        library.append({'action': action.name, 'source': source_name,
                        'first_frame': first, 'last_frame': last, 'fps': scene.render.fps,
                        'loop': kind == 'Run', 'layer': 'full body with left carry arm' if kind == 'Run' else 'upper body with left carry arm'})
        print('BAKED', action.name, first, last, flush=True)
reset(rig)
for o in source_objects:
    bpy.data.objects.remove(o, do_unlink=True)
for action, _ in source_actions.values():
    bpy.data.actions.remove(action)

# The dragon tail is anchored at the same place as Rem's pillow grip. Its own
# skeleton is removed after the mesh is rebound to the existing pillow chain.
dragon_arm, dragon_meshes, dragon_objects = import_model(ASSETS / 'invoker_persona/dragon/trainer_dragon.gltf')
anchor = dragon_arm.matrix_world @ dragon_arm.data.bones['tail_4'].head_local
head = dragon_arm.matrix_world @ dragon_arm.data.bones['head'].head_local
grip = rig_world @ rig.data.bones['pillow_0'].head_local
rotation = Quaternion((0, 0, 1), math.pi) @ Quaternion((1, 0, 0), math.pi / 2)
points = [rotation @ (m.matrix_world @ v.co - anchor) for m in dragon_meshes for v in m.data.vertices]
scale = (grip.z - 0.025) / -min(p.z for p in points)
transform = Matrix.Translation(grip) @ rotation.to_matrix().to_4x4() @ Matrix.Scale(scale, 4) @ Matrix.Translation(-anchor)
dragon_mapping = {'tail_4': 'pillow_0', 'tail_3': 'pillow_1', 'tail_2': 'pillow_s_0',
                  'tail_1': 'pillow_s_1', 'tail_0': 'pillow_s_1'}
dragon_report = []
for mesh in dragon_meshes:
    names = {g.index: g.name for g in mesh.vertex_groups}
    weights = []
    for v in mesh.data.vertices:
        merged = {}
        for a in v.groups:
            if a.weight > 0:
                n = dragon_mapping.get(names[a.group], 'pillow_s_1')
                merged[n] = merged.get(n, 0) + a.weight
        norm = sum(merged.values())
        if norm <= 0:
            raise ValueError(f'Dragon vertex {v.index} is unweighted')
        weights.append({n: w / norm for n, w in merged.items()})
    matrix = transform @ mesh.matrix_world
    if mesh.data.shape_keys:
        for key in mesh.data.shape_keys.key_blocks:
            for v in key.data:
                v.co = matrix @ v.co
    else:
        for v in mesh.data.vertices:
            v.co = matrix @ v.co
    for group in list(mesh.vertex_groups):
        mesh.vertex_groups.remove(group)
    groups = {n: mesh.vertex_groups.new(name=n) for n in sorted({n for row in weights for n in row})}
    for i, row in enumerate(weights):
        for n, w in row.items():
            groups[n].add([i], w, 'REPLACE')
    for modifier in mesh.modifiers:
        if modifier.type == 'ARMATURE':
            modifier.object = rig
    mesh.parent = rig
    mesh.matrix_world = Matrix.Identity(4)
    mesh.name = 'Forged_Dragon_Pillow'
    for c in list(mesh.users_collection):
        c.objects.unlink(mesh)
    bpy.data.collections['Invoker on Rem'].objects.link(mesh)
    dragon_report.append({'mesh': mesh.name, 'vertices': len(weights), 'max_influences': max(map(len, weights)), 'unweighted_vertices': 0})
for o in dragon_objects:
    if o not in dragon_meshes:
        bpy.data.objects.remove(o, do_unlink=True)

# Render comparisons using the original Rem melee action and the new actions.
cam = bpy.data.objects['Review camera']
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
ground = bpy.context.object
ground.name = 'Ground reference'
material = bpy.data.materials.new('Ground reference material')
material.diffuse_color = (0.15, 0.15, 0.15, 1)
ground.data.materials.append(material)
for c in list(ground.users_collection):
    c.objects.unlink(ground)
bpy.data.collections['Preview lighting and cameras'].objects.link(ground)
ground.hide_set(True)
scene.render.resolution_x = 1100
scene.render.resolution_y = 1000
scene.cycles.samples = 24


def render(name, binding=None):
    reset(rig)
    if binding:
        action = binding[0]
        play(rig, binding, round((action.frame_range[0] + action.frame_range[1]) / 2))
    positions = []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for mesh in [o for o in bpy.data.collections['Invoker on Rem'].objects if o.type == 'MESH']:
        obj = mesh.evaluated_get(depsgraph)
        data = obj.to_mesh()
        positions.extend(obj.matrix_world @ v.co for v in data.vertices)
        obj.to_mesh_clear()
    if any(not math.isfinite(c) for p in positions for c in p):
        raise ValueError(f'Non-finite pose {name}')
    low = Vector([min(p[i] for p in positions) for i in range(3)])
    high = Vector([max(p[i] for p in positions) for i in range(3)])
    center = (low + high) / 2
    cam.data.ortho_scale = max(1.85, (high - low).length * 1.12)
    cam.location = center + Vector((2.6, -4, 1.1))
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(PREVIEWS / (name + '.png'))
    bpy.ops.render.render(write_still=True)
    return {'pose': name, 'min': list(low), 'max': list(high), 'finite': True}


checks = [render('dragon_rest'), render('dragon_run_01', bindings['Invoker_Run_01']),
          render('dragon_ranged_03', bindings['Invoker_Ranged_03'])]
melee_binding = next(v for n, v in rem_actions.items() if n.endswith('/melee_quick_1'))
checks.append(render('dragon_rem_melee', melee_binding))
reset(rig)
scene.frame_set(1)
assert signature == [(b.name, b.parent.name if b.parent else None, list(sum((list(r) for r in b.matrix_local), [])))
                     for b in rig.data.bones], 'Rem rest skeleton changed'
report = {'skeleton_bones': len(rest), 'skeleton_unchanged': True, 'animations': library,
          'melee': 'Retained original Rem clips; no Invoker replacement for melee.',
          'left_hand': 'Uses a Rem carry pose so the tail stays in the carrying hand during the new gestures.',
          'dragon_source': 'models/heroes/invoker_kid/invoker_kid_trainer_dragon.vmdl_c',
          'dragon_scale': scale, 'dragon_tail_grip': list(grip), 'dragon_meshes': dragon_report,
          'dragon_bone_mapping': dragon_mapping, 'checks': checks,
          'projectile': 'attack2_anim is a body animation. Projectile appearance requires a separate particle hookup.',
          'remaining': ['Game animation graph routing, fire-rate timing and aim/locomotion blending.',
                        'Directional strafing and transitions; the six source runs are style variants.',
                        'Ground contact across slopes and transitions; cloth-like secondary movement.',
                        'ModelDoc and animation-clip compilation, addon packaging and in-game testing.']}
(REPORTS / 'animation_dragon_prototype.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
bpy.ops.file.pack_all()
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
for o in bpy.data.collections['Invoker on Rem'].objects:
    if o.type == 'MESH':
        o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=str(OUT / 'invoker_rem_dragon.glb'), export_format='GLB',
                          use_selection=True, export_animations=False, export_skins=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'invoker_rem_dragon.blend'))
runpy.run_path(str(ROOT/'scripts/export_animation_library.py'))['finish']()
print('ANIMATION AND DRAGON PROTOTYPE COMPLETE', len(library), 'actions', flush=True)
