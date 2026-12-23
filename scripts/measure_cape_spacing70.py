"""Compare raw long-panel/torso triangle crossings; no native cloth solver."""
import json
import sys
from pathlib import Path
import numpy as np
sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from scipy.spatial import cKDTree
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from cloth_pose46 import Gltf
from triangle_contacts49 import crossing_pairs

ref = Gltf(ROOT / 'reports/cape_transfer/dota_cape.gltf').primitives[0]
parts = json.loads((ROOT / 'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components']
outer_ids = {i for p in parts if p['component'] in (1, 2) for i in p['ids']}
rows, summary = [], {}
for version in (69, 70):
    g = Gltf(ROOT / f'assets/compiled_review/v{version}_garments.gltf')
    cape = next(p for p in g.primitives if p['material'] == 'persona_cape60')
    body = next(p for p in g.primitives if p['material'] == 'invoker_kid_body')
    distance, source = cKDTree(ref['uv']).query(cape['uv'])
    mask = (distance < .001) & np.isin(source, list(outer_ids))
    long = cape['faces'][mask[cape['faces']].all(1)]
    assert len(long) == 552
    torso = body['faces'][((body['positions'][body['faces'], 1] > .30) & (body['positions'][body['faces'], 1] < .92)).all(1) & (body['positions'][body['faces'], 2].mean(1) < 0)]
    for clip in g.anim:
        end = max(float(g.acc(s['input'])[-1, 0]) for s in g.anim[clip]['samplers'])
        for time in np.linspace(0, end, 5):
            world = g.worlds(clip, time)
            cp, bp = g.pose(cape, world), g.pose(body, world)
            ct = BVHTree.FromPolygons(cp.tolist(), long.tolist(), all_triangles=True)
            bt = BVHTree.FromPolygons(bp.tolist(), torso.tolist(), all_triangles=True)
            hits = crossing_pairs(cp, long, bp, torso, ct.overlap(bt))
            rows.append({'build': version, 'clip': clip, 'time': float(time), 'crossing_long_triangles': len({i for i, j in hits})})
    summary[str(version)] = sum(r['crossing_long_triangles'] for r in rows if r['build'] == version)
    print('RAW CONTACTS', version, summary[str(version)], flush=True)
report = {'native_cloth_simulated': False, 'same_552_long_panel_triangles': True, 'samples_per_build': 105,
          'description': 'Sum of crossing long-panel triangle observations against fixed rear-torso faces across exported skeletal poses; not native-game contacts',
          'summary': summary, 'samples': rows}
(ROOT / 'reports/v70_contacts.json').write_text(json.dumps(report, indent=2))
