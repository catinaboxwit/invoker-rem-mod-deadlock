"""Validate ordinary skeletal views before reusing83 images; no native cloth sim."""
import json
import numpy as np
from runtime_common import ROOT
from cloth_pose46 import Gltf
from surface_match47 import match
from cape_support75 import constrained_worlds
a,b=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (83,86)];pairs=[]
for pa in a.primitives:
 pb=next(x for x in b.primitives if x['material']==pa['material'] and len(x['faces'])==len(pa['faces']));pairs.append((pa,pb,match(pa,pb)))
maximum=0
for clip,time in [('weapon_stand_idle',0),('weapon_run_s',5/30),('weapon_run_n',5/30),('weapon_crouch_idle',0),('ability_stand_cast',10/30),('melee_quick_1',7/30),('out_of_combat_stand_idle',0)]:
 wa,wb=constrained_worlds(a,clip,time),constrained_worlds(b,clip,time)
 for pa,pb,mapping in pairs:
  error=float(np.linalg.norm(a.pose(pa,wa)-b.pose(pb,wb)[mapping],axis=1).max());maximum=max(maximum,error)
assert maximum<6e-6,maximum
audit=json.loads((ROOT/'reports/v86_content_audit.json').read_text());shirt=json.loads((ROOT/'reports/build86/upper_back_clearance.json').read_text());assert all(r['penetrating']==0 for r in shirt['rows']);audit.update(ordinary_skeletal_views_maximum_position_error_m=maximum,sampled_upper_back_clearance=shirt,layer_order_dense_grid=json.loads((ROOT/'reports/v83_content_audit.json').read_text())['layer_order_dense_grid']);(ROOT/'reports/v86_content_audit.json').write_text(json.dumps(audit,indent=2));visual=json.loads((ROOT/'reports/v83_visual_review.json').read_text());visual.update(payload_hashes=audit['payload_hashes'],reused83_skeletal_views_after_pose_equivalence_proof=True,ordinary_pose_max_error_m=maximum,short_runtime_motion_intentionally_removed=True,native_game_executed=False);(ROOT/'reports/v86_visual_review.json').write_text(json.dumps(visual,indent=2));print('VISUAL86 ordinary FK views error',maximum,'m; actual runtime short binding changed, no native sim')
