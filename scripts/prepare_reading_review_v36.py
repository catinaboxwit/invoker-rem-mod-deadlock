"""Decode actual compiled particle operators and FX guide hitboxes for review."""
import json
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
p=json.loads((ROOT/'config/runtime_v36_plan.json').read_text());game=Path(p['game'])
fx={n:read(game/(n+'_c'),'DATA') for n in p['seeds'] if n.endswith('.vpcf')}
model=read(game/(p['hero_model']+'_c'),'MDAT')
(ROOT/'reports/v36_compiled_fx.json').write_text(json.dumps({'particles':fx,'mesh_metadata':model},indent=2))
print('DECODED',len(fx),'compiled particles')
