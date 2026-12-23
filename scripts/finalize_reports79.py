"""Bind final guard-only compilation to the verified identical render export."""
import json,hashlib
from pathlib import Path
import numpy as np
from runtime_common import ROOT
hashes=json.loads((ROOT/'reports/build79/rendered_gltf_hashes.json').read_text())
assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in hashes.items()),'guard-only change altered exported geometry or animation'
stage=json.loads((ROOT/'reports/v79_staging.json').read_text());audit=json.loads((ROOT/'reports/v79_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v79_visual_review.json').read_text());guards=json.loads((ROOT/'reports/build79/authoring.json').read_text())['guards'];physics=json.loads((ROOT/'reports/v79_physics.json').read_text())['m_pFeModel'];old=json.loads((ROOT/'reports/v78_physics.json').read_text())['m_pFeModel'];caps=physics['m_TaperedCapsuleRigids'][len(old['m_TaperedCapsuleRigids']):]
for guard,cap in zip(guards,caps):
 shape=guard['source_shape'];expected=np.array([shape['point0']+[shape['radius0']],shape['point1']+[shape['radius1']]])
 assert np.allclose(cap['vSphere'],expected,atol=5e-5,rtol=0)
 assert physics['m_CtrlName'][cap['nNode']]=='spine_3' and cap['nCollisionMask']==guard['mask']
rest=json.loads((ROOT/'reports/build79/guard_rest_clearance.json').read_text());assert not rest['initial_separator_penetrations'] and rest['rear_dynamic_nodes']==38
shirt=json.loads((ROOT/'reports/build79/upper_back_clearance.json').read_text());assert all(r['penetrating']==0 for r in shirt['rows'])
audit.update(stage);audit.update(final_guard_initial_penetrations=0,final_guard_minimum_node_clearance_cm=rest['minimum_clearance_cm'],compiled_guard_endpoints_verified=True,upper_back_clearance=shirt,render_export_exact_before_and_after_final_guard_adjustment=True)
visual.update(payload_hashes=stage['payload_hashes'],render_export_identical_after_guard_only_adjustment=True,render_export_hashes=hashes)
for name,value in [('content_audit',audit),('visual_review',visual)]: (ROOT/f'reports/v79_{name}.json').write_text(json.dumps(value,indent=2))
fitpath=ROOT/'reports/build79/layer_fit.json';fit=json.loads(fitpath.read_text());fit.update(shirt_margin_m=.008,shirt_constraint_region='actual upper-back reference topology in seven skeletal poses',offset_bounds_m=[-.17,.10]);fitpath.write_text(json.dumps(fit,indent=2));print('FINAL79 verified source guard frames, masks,38 clear initial nodes, unchanged render export')
