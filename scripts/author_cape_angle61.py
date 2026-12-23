"""Pitch only the two long cape islands and their matching proxy strips."""
import copy
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT, parse_kv3, serialize, walk
from v23_native import dm

old = json.loads((ROOT / 'config/runtime_v60_plan.json').read_text())
plan = copy.deepcopy(old)
sdk = ROOT.parent / 'tools/Reduced_CSDK_13'
plan.update(version='0.1.0-runtime-test.61-cape-top-pivot', base='staging/v60_compiled',
            payload='staging/v61_compiled', content=str(sdk / 'content/citadel_addons/invoker_rem_capeangle61'),
            game=str(sdk / 'game/citadel_addons/invoker_rem_capeangle61'))
source, content = Path(old['content']), Path(plan['content'])
shutil.copytree(source, content, dirs_exist_ok=True)
out = ROOT / 'reports/build61'
out.mkdir(exist_ok=True)
d = dm.load(str(source / old['hero_dmx']))
mesh = next(e for e in d.elements if e.type == 'DmeMesh' and e.name == 'PersonaCape60_Main')
parts = json.loads((ROOT / 'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components']
selected = np.array(sorted(i for p in parts if p['component'] in (1, 2) for i in p['ids']))
state = mesh['currentState']
positions = np.array(state['position$0'], float)
top = positions[selected, 2].max()
top_ids = selected[positions[selected, 2] >= top - .001 / .0254]
pivot = positions[top_ids].mean(0)
# Native X points forwards, Y is lateral, Z upwards. Positive Y pitch moves
# a hanging hem backwards; it is clockwise in the side view with the face right.
rotation = Rotation.from_euler('y', 35., degrees=True).as_matrix()


def rotate_state(vertex_state, indices):
    points = np.array(vertex_state['position$0'], float)
    before = points.copy()
    points[indices] = (points[indices] - pivot) @ rotation.T + pivot
    vertex_state['position$0'] = dm.make_array([dm.Vector3(v.tolist()) for v in points], dm.Vector3)
    if 'normal$0' in vertex_state:
        pi = np.array(vertex_state['position$0Indices'])
        ni = np.array(vertex_state['normal$0Indices'])
        corners = np.isin(pi, indices)
        normals = np.array(vertex_state['normal$0'], float).tolist()
        selected_normals = set(ni[corners])
        shared = selected_normals & set(ni[~corners])
        for old_id in sorted(selected_normals):
            new_normal = (rotation @ np.array(normals[old_id])).tolist()
            if old_id in shared:
                new_id = len(normals)
                normals.append(new_normal)
                ni[corners & (ni == old_id)] = new_id
            else:
                normals[old_id] = new_normal
        vertex_state['normal$0'] = dm.make_array([dm.Vector3(v) for v in normals], dm.Vector3)
        vertex_state['normal$0Indices'] = dm.make_array(ni.tolist(), int)
    if 'tangent$0' in vertex_state:
        raise AssertionError('Unexpected authored tangents; rotate or regenerate explicitly')
    untouched = np.ones(len(points), bool)
    untouched[indices] = False
    assert np.array_equal(points[untouched], before[untouched])
    return before, points


done = set()
for vs in [mesh['currentState'], *mesh.get('baseStates', [])]:
    if id(vs) in done:
        continue
    done.add(id(vs))
    before, after = rotate_state(vs, selected)
d.write(str(content / plan['hero_dmx']), 'binary', 9)

# Rotate both fixed and moving points on the two outer strips by the same
# rigid transform. The short middle strips, collar/bow/tie, guards, weights,
# skeleton bind frames and all motion paint remain exactly as authored in 60.
proxy_file = 'models/invoker_rem/personacape60/proxy_4.dmx'
q = dm.load(str(source / proxy_file))
proxy_mesh = next(e for e in q.elements if e.type == 'DmeMesh')
proxy_indices = np.r_[0:10, 26:36]
done = set()
for vs in [proxy_mesh['currentState'], *proxy_mesh.get('baseStates', [])]:
    if id(vs) in done:
        continue
    done.add(id(vs))
    proxy_before, proxy_after = rotate_state(vs, proxy_indices)
q.write(str(content / proxy_file), 'binary', 9)

# Bind frames deliberately stay in place: recompilation derives the correct
# output-bone offsets from the moved cage. This also preserves the short
# center piece, which has a small shared influence from the outer tail bones.
shutil.copytree(ROOT / plan['base'], Path(plan['game']), dirs_exist_ok=True)
(ROOT / 'config/runtime_v61_plan.json').write_text(json.dumps(plan, indent=2))
report = {
    'base_build': 60, 'angle_degrees': 35., 'native_axis': 'positive Y / lateral',
    'direction': 'clockwise with character facing right; hem away from back',
    'pivot_source_units': pivot.tolist(), 'pivot_m': (pivot * .0254).tolist(),
    'pivot_top_band_vertex_ids': top_ids.tolist(), 'rotation': rotation.tolist(),
    'rotated_mesh': mesh.name, 'rotated_components': [1, 2],
    'rotated_vertex_ids': selected.tolist(), 'rotated_vertices': len(selected),
    'rotated_proxy_slots': proxy_indices.tolist(), 'rotated_proxy_points': len(proxy_indices),
    'fixed_proxy_points_also_rotated': [0, 3, 26, 29],
    'skeleton_and_skin_weights_unchanged': True,
    'short_center_cape_collar_bow_tie_and_other_meshes_unchanged': True,
    'colliders_and_cloth_motion_paint_unchanged': True,
    'maximum_mesh_displacement_m': float(np.linalg.norm(after - before, axis=1).max() * .0254),
    'maximum_proxy_displacement_m': float(np.linalg.norm(proxy_after - proxy_before, axis=1).max() * .0254),
    'source_hero_sha256': hashlib.sha256((source / old['hero_dmx']).read_bytes()).hexdigest(),
    'native_game_tested': False,
}
(out / 'authoring.json').write_text(json.dumps(report, indent=2))
print('AUTHORED61', report['rotated_vertices'], 'vertices,', report['rotated_proxy_points'], 'proxy points; pivot m', report['pivot_m'])
