import json,sys
from pathlib import Path
sys.path.insert(0,'scripts');from inspect_secondary_motion import read;from runtime_common import parse_kv3
p=json.loads(Path('config/runtime_v23_plan.json').read_text());g=Path(p['game']);d=read(g/(p['hero_model']+'_c'),'DATA');m=parse_kv3(d['m_modelInfo']['m_keyValueText']);print('bones',len(d['m_modelSkeleton']['m_boneName']));print('orient',len([c for c in m['BoneConstraintList'] if c.get('_class')=='COrientConstraint']) if isinstance(m['BoneConstraintList'],list) else str(m['BoneConstraintList'])[:300]);Path('reports/v23_model.json').write_text(json.dumps(d,indent=2));Path('reports/v23_physics.json').write_text(json.dumps(read(g/(p['hero_model']+'_c'),'PHYS'),indent=2));print('meta type',type(m['BoneConstraintList']))
