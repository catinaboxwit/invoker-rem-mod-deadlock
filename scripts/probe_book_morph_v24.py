import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from v23_native import dm
p=json.loads(Path('config/runtime_v23_plan.json').read_text())
for tag,file in [('hero',Path(p['content'])/p['hero_dmx']),('book',Path(p['content'])/p['native_case_dmx'])]:
 d=dm.load(str(file));mesh=next(e for e in d.elements if e.type=='DmeMesh');print(tag,'rootkeys',d.root.keys(),'meshkeys',mesh.keys())
 for e in d.elements:
  if e.type in ['DmeVertexDeltaData','DmeCombinationOperator','DmeCombinationInputControl','DmeCombinationDominationRule']:
   print(e.type,e.name,{k:(len(e[k]) if isinstance(e[k],list) else str(e[k])[:160]) for k in e.keys()});break
 for e in d.elements:
  if e.type=='DmeCombinationOperator':print('OP',[(k,str(e[k])[:300]) for k in e.keys()]);print('control0',dict(e['controls'][0]));break
