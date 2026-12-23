import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from inspect_secondary_motion import read;from runtime_common import parse_kv3
p=json.loads(Path('config/runtime_v24_plan.json').read_text());g=Path(p['game']);d=read(g/(p['hero_model']+'_c'),'DATA');Path('reports/v24_model.json').write_text(json.dumps(d,indent=2));Path('reports/v24_physics.json').write_text(json.dumps(read(g/(p['hero_model']+'_c'),'PHYS'),indent=2));m=parse_kv3(d['m_modelInfo']['m_keyValueText']);print('lastdrivers',m['BoneConstraintList'][-2:]);print('bones',len(d['m_modelSkeleton']['m_boneName']))
