"""Assemble the persona and fit its existing skin weights to Rem's unchanged rig.

Run in Blender with --factory-startup and an isolated user profile.
"""
import json
import math
import runpy
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
REPORTS = ROOT / 'reports'
REPORTS.mkdir(exist_ok=True)
PREVIEWS = ASSETS / 'rigged' / 'previews'
PREVIEWS.mkdir(parents=True, exist_ok=True)
GLOBAL_SCALE = 0.44


def import_gltf(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objects = list(set(bpy.data.objects) - before)
    arms = [o for o in objects if o.type == 'ARMATURE']
    if len(arms) != 1:
        raise ValueError(f'{path}: expected one armature, got {len(arms)}')
    arm = arms[0]
    meshes = [o for o in objects if o.type == 'MESH' and any(
        m.type == 'ARMATURE' and m.object == arm for m in o.modifiers)]
    return arm, meshes, objects


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def move_to(obj, coll):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    coll.objects.link(obj)


def world_head(arm, name):
    return arm.matrix_world @ arm.data.bones[name].head_local


def target_name(name, target):
    if name in target.data.bones:
        return name, 'same anatomical bone name'
    if name.startswith('finger_pinky_meta_'):
        return name.replace('pinky', 'ring'), 'fifth finger follows ring metacarpal'
    if name.startswith('finger_pinky_'):
        return name.replace('pinky', 'ring'), 'fifth finger follows ring finger'
    if name.startswith('deltoid_0_'):
        return 'arm_upper_' + name[-1], 'shoulder helper merged into upper arm'
    if name.startswith('thigh_0_'):
        return 'leg_upper_' + name[-1], 'thigh helper merged into upper leg'
    if name in ('head_child', 'cowlick_0', 'cowlick_1'):
        return 'head', 'head or hair follows head'
    if name.startswith('cape_sleeves'):
        return 'arm_lower_' + name[-1].upper(), 'sleeve cloth follows forearm'
    if name.startswith('cape_collar') or name.startswith('cape_tail') or name.startswith('tie_'):
        return 'spine_3', 'cloth follows upper torso; no cloth simulation'
    if name.startswith('bow_rear'):
        return 'spine_2', 'rear bow follows torso; no cloth simulation'
    raise ValueError(f'No reviewed mapping rule for {name}')


def fit_anchor(name, source):
    # Preserve the fifth finger's separation by applying the ring-finger frame
    # to it, rather than moving both sets of joints onto identical positions.
    if name.startswith('finger_pinky_meta_'):
        return 'hand_' + name[-1]
    if name.startswith('finger_pinky_'):
        return name.replace('pinky', 'ring')
    if name.startswith('deltoid_0_'):
        return 'arm_upper_' + name[-1]
    if name.startswith('thigh_0_'):
        return 'leg_upper_' + name[-1]
    if name.startswith('cowlick') or name == 'head_child':
        return 'head'
    b = source.data.bones[name]
    while b and b.name not in common:
        b = b.parent
    if not b:
        raise ValueError(f'No fitting ancestor for {name}')
    return b.name


def frame_transform(name, source, target):
    ends = {'pelvis': 'spine_0', 'spine_0': 'spine_1', 'spine_1': 'spine_2',
            'spine_2': 'spine_3', 'spine_3': 'neck_0', 'neck_0': 'head'}
    for side in ('L', 'R'):
        ends.update({f'clavicle_{side}': f'arm_upper_{side}',
                     f'arm_upper_{side}': f'arm_lower_{side}',
                     f'arm_lower_{side}': f'hand_{side}',
                     f'hand_{side}': f'finger_middle_0_{side}',
                     f'leg_upper_{side}': f'leg_lower_{side}',
                     f'leg_lower_{side}': f'ankle_{side}',
                     f'ankle_{side}': f'ball_{side}'})
        for finger in ('index', 'middle', 'ring', 'thumb'):
            ends[f'finger_{finger}_0_{side}'] = f'finger_{finger}_1_{side}'
            ends[f'finger_{finger}_1_{side}'] = f'finger_{finger}_2_{side}'
    a = world_head(source, name)
    b = world_head(target, name)
    if name == 'head':
        sv = a - world_head(source, 'neck_0')
        tv = b - world_head(target, 'neck_0')
        ratio = GLOBAL_SCALE
    elif name in ends:
        sv = world_head(source, ends[name]) - a
        tv = world_head(target, ends[name]) - b
        ratio = tv.length / sv.length
    else:
        parent = source.data.bones[name].parent
        if parent and parent.name in target.data.bones:
            sv = a - world_head(source, parent.name)
            tv = b - world_head(target, parent.name)
            ratio = tv.length / sv.length if sv.length > 1e-6 else GLOBAL_SCALE
        else:
            sv = tv = Vector((0, 0, 1))
            ratio = GLOBAL_SCALE
    axis = sv.normalized()
    rotation = sv.rotation_difference(tv).to_matrix()
    # Anisotropic scaling along the anatomical segment; transverse thickness
    # keeps the persona's own shape at the overall character scale.
    stretch = Matrix.Identity(3) * GLOBAL_SCALE
    for i in range(3):
        for j in range(3):
            stretch[i][j] += (ratio - GLOBAL_SCALE) * axis[i] * axis[j]
    linear = rotation @ stretch
    return Matrix.Translation(b) @ linear.to_4x4() @ Matrix.Translation(-a)


def reset_pose(arm):
    arm.animation_data_clear()
    arm.matrix_world = target_rest_world
    for b in arm.pose.bones:
        b.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def signature(arm):
    return [(b.name, b.parent.name if b.parent else None,
             [float(v) for row in b.matrix_local for v in row]) for b in arm.data.bones]


bpy.ops.wm.read_factory_settings(use_empty=True)
source, meshes, source_objects = import_gltf(ASSETS / 'invoker_persona/full/invoker_kid.gltf')
source.name = 'Invoker_Source'
source_collection = collection('Invoker persona source')
for o in source_objects:
    move_to(o, source_collection)
mesh_labels = {meshes[0]: 'Invoker_Body'}
part_alignment = {}
for part in ('cape', 'hair', 'shoulder', 'sleeves'):
    label = 'invoker_kid_' + part
    arm, items, objects = import_gltf(ASSETS / f'invoker_persona/parts/{label}/{label}.gltf')
    max_error = max((world_head(source, b.name) - world_head(arm, b.name)).length
                    for b in arm.data.bones if b.name in source.data.bones)
    part_alignment[part] = max_error
    if max_error > 0.0001:
        raise ValueError(f'{part} bind pose mismatch: {max_error}')
    for mesh in items:
        for modifier in mesh.modifiers:
            if modifier.type == 'ARMATURE':
                modifier.object = source
        world = mesh.matrix_world.copy()
        mesh.parent = source
        mesh.matrix_world = world
        mesh_labels[mesh] = 'Invoker_' + part.title()
        move_to(mesh, source_collection)
        meshes.append(mesh)
    for o in objects:
        if o not in items:
            bpy.data.objects.remove(o, do_unlink=True)
for mesh, label in mesh_labels.items():
    mesh.name = label
bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS / 'invoker_persona.blend'))

target, rem_meshes, target_objects = import_gltf(ASSETS / 'rem/animation_reference/rem_animations.gltf')
target.name = 'Rem_Rig'
target_rest_world = target.matrix_world.copy()
original_signature = signature(target)
rig_collection = collection('Rem skeleton')
move_to(target, rig_collection)
reference_collection = collection('Rem original meshes - reference')
for obj in target_objects:
    if obj != target:
        move_to(obj, reference_collection)
        obj.hide_render = True
        obj.hide_set(True)
reference_collection.hide_render = True

# Keep imported Rem actions and their Blender action-slot bindings for checks.
actions = {}
if target.animation_data:
    for track in target.animation_data.nla_tracks:
        for strip in track.strips:
            strip.action.use_fake_user = True
            actions[strip.action.name] = (strip.action, strip.action_slot)
    if target.animation_data.action:
        a = target.animation_data.action
        a.use_fake_user = True
        actions[a.name] = (a, target.animation_data.action_slot)
reset_pose(target)
excluded_actions = [name for name in actions if not name.startswith('models/heroes_wip/familiar/clips/')]
for name in excluded_actions:
    action, _ = actions.pop(name)
    bpy.data.actions.remove(action)
reference_rig = json.loads((REPORTS / 'rem.json').read_text(encoding='utf-8'))['armatures'][0]
reference_bones = {b['name']: b for b in reference_rig['bones']}
reference_rest_error = max((world_head(target, n) - Vector(b['head'])).length
                           for n, b in reference_bones.items())
if reference_rest_error > 1e-5:
    raise ValueError(f'Rem animation-reference rest skeleton differs: {reference_rest_error}')
common = set(source.data.bones.keys()) & set(target.data.bones.keys())
matrices = {n: frame_transform(n, source, target) for n in common}
mapping = {}
rules = {}
for mesh in meshes:
    for group in mesh.vertex_groups:
        if not any(a.group == group.index and a.weight > 0 for v in mesh.data.vertices for a in v.groups):
            continue
        dest, rule = target_name(group.name, target)
        if dest not in target.data.bones:
            raise ValueError(f'{group.name}: missing target {dest}')
        mapping[group.name] = dest
        rules[group.name] = rule

final_collection = collection('Invoker on Rem')
mesh_reports = []
for mesh in meshes:
    names = {g.index: g.name for g in mesh.vertex_groups}
    original_world = mesh.matrix_world.copy()
    weights = []
    transforms = []
    for vertex in mesh.data.vertices:
        assigned = [(names[a.group], a.weight) for a in vertex.groups if a.weight > 0]
        total = sum(w for _, w in assigned)
        if total <= 1e-8:
            raise ValueError(f'{mesh.name}: unweighted source vertex {vertex.index}')
        transform = Matrix(((0.,) * 4,) * 4)
        merged = {}
        for name, weight in assigned:
            weight /= total
            transform += matrices[fit_anchor(name, source)] * weight
            dest = mapping[name]
            merged[dest] = merged.get(dest, 0.0) + weight
        transforms.append(transform @ original_world)
        kept = sorted(merged.items(), key=lambda x: -x[1])[:4]
        norm = sum(w for _, w in kept)
        weights.append({n: w / norm for n, w in kept})
    if mesh.data.shape_keys:
        for key in mesh.data.shape_keys.key_blocks:
            for i, point in enumerate(key.data):
                point.co = transforms[i] @ point.co
    else:
        for i, vertex in enumerate(mesh.data.vertices):
            vertex.co = transforms[i] @ vertex.co
    for group in list(mesh.vertex_groups):
        mesh.vertex_groups.remove(group)
    groups = {n: mesh.vertex_groups.new(name=n) for n in sorted({n for w in weights for n in w})}
    for i, row in enumerate(weights):
        for name, value in row.items():
            groups[name].add([i], value, 'REPLACE')
    for mod in mesh.modifiers:
        if mod.type == 'ARMATURE':
            mod.object = target
            mod.use_deform_preserve_volume = False
    mesh.parent = target
    mesh.matrix_world = Matrix.Identity(4)
    move_to(mesh, final_collection)
    mesh_reports.append({'name': mesh.name, 'vertices': len(weights),
                         'max_influences': max(map(len, weights)),
                         'max_weight_sum_error': max(abs(sum(w.values()) - 1) for w in weights),
                         'unweighted_vertices': sum(not w for w in weights)})

# The result retains Rem's exact armature; remove the now obsolete source rig.
for o in list(source_collection.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.data.collections.remove(source_collection)
assert signature(target) == original_signature, 'Target skeleton changed'
target.show_in_front = True
target.data.display_type = 'OCTAHEDRAL'
target['Rigging notes'] = 'Persona fitted to Rem rest joints; pinky shares ring finger; cloth bound to torso/forearms.'

def evaluated_positions():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    result = []
    for mesh in meshes:
        evaluated = mesh.evaluated_get(depsgraph)
        temporary = evaluated.to_mesh()
        result.extend(evaluated.matrix_world @ v.co for v in temporary.vertices)
        evaluated.to_mesh_clear()
    return result


rest_positions = evaluated_positions()
pose_checks = []
for action_name, (action, slot) in actions.items():
    reset_pose(target)
    target.animation_data_create()
    target.animation_data.action = action
    target.animation_data.action_slot = slot
    scene = bpy.context.scene
    scene.frame_set(round((action.frame_range[0] + action.frame_range[1]) / 2))
    bpy.context.view_layer.update()
    points = evaluated_positions()
    movements = [(a - b).length for a, b in zip(rest_positions, points)]
    if any(not math.isfinite(c) for p in points for c in p):
        raise ValueError(f'Non-finite geometry in {action_name}')
    pose_checks.append({'action': action_name, 'frame': scene.frame_current,
                        'max_vertex_displacement': max(movements),
                        'moved_vertices': sum(v > 0.0001 for v in movements)})
reset_pose(target)
bpy.context.scene.frame_set(1)

# Render a simple review scene. The mesh and material files remain editable.
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x = 900
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new('Preview world')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.18, 0.18, 0.18, 1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.5
scene.view_settings.view_transform = 'AgX'
preview_collection = collection('Preview lighting and cameras')
for name, pos, energy, size in [('Key', (2, -3, 4), 220, 4), ('Fill', (-3, -1, 2), 150, 3), ('Rim', (0, 3, 3), 200, 3)]:
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = size
    obj = bpy.data.objects.new(name, data)
    preview_collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (Vector((0, 0, 0.75)) - obj.location).to_track_quat('-Z', 'Y').to_euler()
cam_data = bpy.data.cameras.new('Review camera')
cam = bpy.data.objects.new('Review camera', cam_data)
preview_collection.objects.link(cam)
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 1.85
scene.camera = cam


def render(name, location, center=None):
    center = Vector((0, 0.0, 0.72)) if center is None else center
    cam.location = location
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(PREVIEWS / (name + '.png'))
    bpy.ops.render.render(write_still=True)


render('rest_front', (0, -4, 0.85))
render('rest_threequarter', (2.5, -4, 1.6))
for action_suffix, preview_name in [('aim_idle', 'rem_aim_pose'), ('jump_ground', 'rem_jump_pose')]:
    action_name = next((n for n in actions if n.endswith('/' + action_suffix)), None)
    if action_name is None:
        continue
    action, slot = actions[action_name]
    target.animation_data_create()
    target.animation_data.action = action
    target.animation_data.action_slot = slot
    scene.frame_set(round((action.frame_range[0] + action.frame_range[1]) / 2))
    points = evaluated_positions()
    center = Vector(tuple((min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3)))
    render(preview_name, center + Vector((2.5, -4, 0.88)), center)
    reset_pose(target)
    scene.frame_set(1)
cam.location = (2.5, -4, 1.6)
cam.rotation_euler = (Vector((0, 0, 0.72)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

report = {'target_skeleton_unchanged': signature(target) == original_signature,
          'rest_position_error_vs_original_rem': reference_rest_error,
          'target_bones': len(target.data.bones), 'global_transverse_scale': GLOBAL_SCALE,
          'part_bind_pose_max_errors': part_alignment, 'meshes': mesh_reports,
          'mapping': mapping, 'mapping_reasons': rules, 'pose_checks': pose_checks,
          'excluded_embedded_animation_previews': excluded_actions,
          'limitations': ['Fifth finger shares ring finger animation.',
                         'Persona cloth and hair use rigid body-bone bindings; no cloth simulation.',
                         'Book and spell orbs omitted from the character body.',
                         'Rem alternate meshes kept hidden as references.',
                         'ModelDoc compilation and in-game testing still required.']}
(REPORTS / 'invoker_on_rem.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
bpy.ops.object.select_all(action='DESELECT')
for mesh in meshes:
    mesh.select_set(True)
target.select_set(True)
bpy.context.view_layer.objects.active = target
bpy.ops.export_scene.gltf(filepath=str(ASSETS / 'rigged/invoker_on_rem.glb'), export_format='GLB',
                          use_selection=True, export_animations=False, export_skins=True,
                          export_all_influences=False)
runpy.run_path(str(ROOT / 'scripts/prepare_review_scene.py'))['prepare']()
bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS / 'rigged/invoker_on_rem.blend'))
print('BUILD COMPLETE', json.dumps({'meshes': len(meshes), 'bones': len(target.data.bones), 'poses': len(pose_checks)}))
