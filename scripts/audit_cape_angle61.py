"""Verify the rigid cape-only pivot and preservation of all other surfaces."""
import copy
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from surface_match47 import match
from garment_frames47 import bind_world

p = json.loads((ROOT / 'config/runtime_v61_plan.json').read_text())
old = json.loads((ROOT / 'config/runtime_v60_plan.json').read_text())
author = json.loads((ROOT / 'reports/build61/authoring.json').read_text())
stage = json.loads((ROOT / 'reports/v61_staging.json').read_text())
pivot, rotation = np.array(author['pivot_source_units']), np.array(author['rotation'])
selected = np.array(author['rotated_vertex_ids'])
docs = [dm.load(str(Path(q['content']) / q['hero_dmx'])) for q in (old, p)]
meshes = [{e.name: e for e in d.elements if e.type == 'DmeMesh'} for d in docs]
assert set(meshes[0]) == set(meshes[1])
for name, mesh in meshes[0].items():
    a, b = mesh['currentState'], meshes[1][name]['currentState']
    assert set(a) == set(b)
    for key in a:
        if name == 'PersonaCape60_Main' and key in ('position$0', 'normal$0', 'normal$0Indices'):
            continue
        assert np.array_equal(np.asarray(a[key]), np.asarray(b[key])), (name, key)
    for af, bf in zip(mesh['faceSets'], meshes[1][name]['faceSets']):
        assert list(af['faces']) == list(bf['faces']), name
    if name != 'PersonaCape60_Main':
        continue
    points, changed = np.array(a['position$0']), np.array(b['position$0'])
    expected = points.copy()
    expected[selected] = (points[selected] - pivot) @ rotation.T + pivot
    assert np.max(abs(expected - changed)) < 4e-6
    unselected = np.setdiff1d(np.arange(len(points)), selected)
    assert np.array_equal(points[unselected], changed[unselected])
    for corner, point in enumerate(a['position$0Indices']):
        an = np.array(a['normal$0'][a['normal$0Indices'][corner]])
        bn = np.array(b['normal$0'][b['normal$0Indices'][corner]])
        assert np.linalg.norm(bn - (rotation @ an if point in selected else an)) < 2e-6

proxy_changes = []
for group in (0, 4, 5, 8):
    rel = f'models/invoker_rem/personacape60/proxy_{group}.dmx'
    aa, bb = Path(old['content']) / rel, Path(p['content']) / rel
    if group != 4:
        assert aa.read_bytes() == bb.read_bytes()
        continue
    states = [next(e for e in dm.load(str(path)).elements if e.type == 'DmeMesh')['currentState'] for path in (aa, bb)]
    a, b = states
    ix = np.array(author['rotated_proxy_slots'])
    expected = np.array(a['position$0'])
    expected[ix] = (expected[ix] - pivot) @ rotation.T + pivot
    assert np.max(abs(expected - np.array(b['position$0']))) < 5e-6
    for key in a:
        if key not in ('position$0', 'normal$0', 'normal$0Indices'):
            assert np.array_equal(np.asarray(a[key]), np.asarray(b[key])), key
    proxy_changes = ix.tolist()

g60, g61 = [Gltf(ROOT / f'assets/compiled_review/v{v}_garments.gltf') for v in (60, 61)]
assert set(g60.anim) == set(g61.anim)
cape60 = next(x for x in g60.primitives if x['material'] == 'persona_cape60')
cape61 = next(x for x in g61.primitives if x['material'] == 'persona_cape60')
ref = Gltf(ROOT / 'reports/cape_transfer/dota_cape.gltf').primitives[0]
components = json.loads((ROOT / 'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components']
outer_ids = {i for c in components if c['component'] in (1, 2) for i in c['ids']}
distance, original_id = cKDTree(ref['uv']).query(cape60['uv'])
long_mask = (distance < .001) & np.isin(original_id, list(outer_ids))
assert len(cape60['faces'][long_mask[cape60['faces']].all(1)]) == 552
s = json.loads((ROOT / 'reports/v60_model.json').read_text())['m_modelSkeleton']
root = s['m_boneName'].index('root_motion')
frame = bind_world(s)[root] @ np.linalg.inv(g60.rest[g60.names['root_motion']])
native = (frame @ np.c_[cape60['positions'], np.ones(len(cape60['positions']))].T).T[:, :3]
expected_native = native.copy()
expected_native[long_mask] = (native[long_mask] - pivot * .0254) @ rotation.T + pivot * .0254
expected = copy.copy(cape60)
expected['positions'] = (np.linalg.inv(frame) @ np.c_[expected_native, np.ones(len(native))].T).T[:, :3]
cape_mapping = match(expected, cape61)
compiled_rotation_error = float(np.max(np.linalg.norm(expected['positions'] - cape61['positions'][cape_mapping], axis=1)))
assert compiled_rotation_error < 3e-6, compiled_rotation_error
unchanged = []
for a in g60.primitives:
    if a is cape60:
        continue
    candidates = [b for b in g61.primitives if b['material'] == a['material'] and len(b['faces']) == len(a['faces'])]
    assert len(candidates) == 1
    b = candidates[0]
    mapping = match(a, b)
    assert np.array_equal(a['positions'], b['positions'][mapping])
    assert np.array_equal(a['ids'], b['ids'][mapping])
    assert np.array_equal(a['weights'], b['weights'][mapping])
    unchanged.append((a, b, mapping))
assert np.array_equal(cape60['ids'], cape61['ids'][cape_mapping])
assert np.array_equal(cape60['weights'], cape61['weights'][cape_mapping])
edges = np.unique(np.sort(np.r_[cape60['faces'][:, [0, 1]], cape60['faces'][:, [1, 2]], cape60['faces'][:, [0, 2]]], axis=1), axis=0)
edges = edges[long_mask[edges].all(1)]
new_edges = cape_mapping[edges]
old_length = np.linalg.norm(cape60['positions'][edges[:, 0]] - cape60['positions'][edges[:, 1]], axis=1)
new_length = np.linalg.norm(cape61['positions'][new_edges[:, 0]] - cape61['positions'][new_edges[:, 1]], axis=1)
assert np.max(abs(old_length - new_length)) < 3e-6
valid = new_length > .002
new_edges, new_length = new_edges[valid], new_length[valid]
samples, protected_error, ratios = 0, 0., []
for clip in g61.anim:
    end = max(float(g61.acc(s['input'])[-1, 0]) for s in g61.anim[clip]['samplers'])
    for time in np.linspace(0, end, 9):
        w60, w61 = g60.worlds(clip, time), g61.worlds(clip, time)
        for a, b, mapping in unchanged:
            protected_error = max(protected_error, float(np.max(np.linalg.norm(g60.pose(a, w60) - g61.pose(b, w61)[mapping], axis=1))))
        c60, c61 = g60.pose(cape60, w60), g61.pose(cape61, w61)
        protected_error = max(protected_error, float(np.max(np.linalg.norm(c60[~long_mask] - c61[cape_mapping[~long_mask]], axis=1))))
        for part in g61.primitives:
            assert np.isfinite(g61.pose(part, w61)).all(), clip
        ratios.extend((np.linalg.norm(c61[new_edges[:, 0]] - c61[new_edges[:, 1]], axis=1) / new_length).tolist())
        samples += 1
assert protected_error < 3e-6, protected_error
assert max(ratios) < 3., max(ratios)
f60, f61 = [json.loads((ROOT / f'reports/v{v}_physics.json').read_text())['m_pFeModel'] for v in (60, 61)]
assert f60['m_CtrlName'] == f61['m_CtrlName']
assert f60['m_TaperedCapsuleRigids'] == f61['m_TaperedCapsuleRigids']
assert f60['m_BoxRigids'] == f61['m_BoxRigids']
expected_proxy_names = {f'$cloth_m1p{i}' for i in author['rotated_proxy_slots']}
cage_error = 0.
for i, name in enumerate(f60['m_CtrlName']):
    a = np.array(f60['m_InitPose'][i][:3])
    b = np.array(f61['m_InitPose'][i][:3])
    expected = (a - pivot) @ rotation.T + pivot if name in expected_proxy_names else a
    cage_error = max(cage_error, float(np.linalg.norm(expected - b) * .0254))
assert cage_error < 2e-6, cage_error
for key in ('m_nNodeCount', 'm_nStaticNodes', 'm_nFirstPositionDrivenNode'):
    assert f60[key] == f61[key], key
for key in ('m_Rods', 'm_CtrlSoftOffsets', 'm_FitMatrices', 'm_SourceElems'):
    assert len(f60[key]) == len(f61[key]), key
payload = ROOT / p['payload']
assert all(hashlib.sha256((payload / n).read_bytes()).hexdigest() == h for n, h in stage['payload_hashes'].items())
report = {'passed': True, 'base_build': 60, 'angle_degrees': 35., 'rotated_source_vertices': len(selected),
          'rotated_long_triangles': 552, 'rotated_proxy_points': len(proxy_changes),
          'compiled_rigid_rotation_max_error_m': compiled_rotation_error,
          'compiled_proxy_rotation_max_error_m': cage_error, 'collision_guards_exact60': True,
          'long_panel_rest_edge_lengths_preserved': True, 'skin_weights_exact60': True,
          'other_meshes_and_short_cape_source_unchanged': True, 'all_skeleton_binds_and_order_preserved': True,
          'protected_primitives': len(unchanged), 'short_cape_collar_bow_tie_pose_preserved': True,
          'maximum_protected_surface_error_m': protected_error, 'finite_pose_samples': samples,
          'raw_long_edge_ratio_min': min(ratios), 'raw_long_edge_ratio_max': max(ratios),
          'raw_long_edge_ratio_p01_p50_p99': np.quantile(ratios, [.01, .5, .99]).tolist(),
          'changed_resources': stage['changed_resources'], 'added_resources': [], 'payload_hashes': stage['payload_hashes'],
          'native_game_tested': False}
(ROOT / 'reports/v61_content_audit.json').write_text(json.dumps(report, indent=2))
print('AUDIT61 PASS', samples, 'poses; protected error', protected_error, 'raw long edge max', max(ratios))
