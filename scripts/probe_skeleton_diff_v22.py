import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from inspect_secondary_motion import read
p=json.loads(Path('config/runtime_v22_plan.json').read_text());n=read(Path(p['game'])/(p['hero_model']+'_c'),'DATA')['m_modelSkeleton'];o=read(Path('staging/v21_compiled')/(p['hero_model']+'_c'),'DATA')['m_modelSkeleton'];print([(k,len(n[k]) if isinstance(n[k],list) else n[k]) for k in n if n[k]!=o[k]])
for k in n:
 if n[k]!=o[k] and isinstance(n[k],list):print(k,[(o['m_boneName'][i],a,b) for i,(a,b) in enumerate(zip(o[k],n[k])) if a!=b][:10])
