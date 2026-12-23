import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'scripts');from audit_v13_mesh import load
for a,b in zip(load('v23_stock_motion.gltf'),load('v23_claw_motion.gltf')):print(a['material'],len(a['positions']),len(b['positions']),len(a['indices'])==len(b['indices']),a['indices']==b['indices'])
p=json.loads(Path('config/runtime_v23_plan.json').read_text());base=Path('staging/v22_compiled');g=Path(p['game']);extra=[]
for f in base.rglob('*_c'):
 rel=f.relative_to(base);other=g/rel
 if other.exists() and f.read_bytes()!=other.read_bytes() and 'vmorf' in str(rel):extra.append(str(rel))
print('changed morph textures',extra)
