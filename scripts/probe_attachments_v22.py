import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from inspect_secondary_motion import read
p=Path('staging/v22_compiled/models/heroes_wip/familiar/familiar_wip.vmdl_c')
for b in ['CTRL','MDAT']:
 try:
  d=read(p,b);print(b,d.keys());print(str(d)[:700])
  Path('reports/v22_'+b.lower()+'_inspect.json').write_text(json.dumps(d,indent=2))
 except Exception as e:print(type(e).__name__,str(e)[:100])
