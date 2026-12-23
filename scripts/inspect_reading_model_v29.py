"""Refresh the compiled model and physics data used by the skeletal reviewer."""
import json
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
p=json.loads((ROOT/'config/runtime_v29_plan.json').read_text());f=Path(p['game'])/(p['hero_model']+'_c')
for block,name in [('DATA','model'),('PHYS','physics')]:
 (ROOT/f'reports/v29_{name}.json').write_text(json.dumps(read(f,block),indent=2))
print('COMPILED SKELETAL BOOK DATA REFRESHED')
