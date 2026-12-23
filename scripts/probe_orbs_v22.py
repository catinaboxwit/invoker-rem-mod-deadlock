import sys,importlib.util,json,numpy as np
from pathlib import Path
sys.path.insert(0,'scripts');from runtime_common import ROOT
spec=importlib.util.spec_from_file_location('dm',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
p=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());d=dm.load(str(Path(p['content'])/p['hero_dmx']));m=next(e for e in d.elements if e.type=='DmeModel');print('model keys',m.keys());print('hand',[(i,j.name,dict(j['transform'])) for i,j in enumerate(m['jointList']) if j.name=='hand_R']);
for x in (e for e in d.elements if e.type=='DmeMesh'):
 v=x['currentState'];print(x.name,len(v['position$0']),[(f['material']['mtlName'],len(f['faces'])) for f in x['faceSets']])
 if 'Orb' in x.name:
  pos=np.array([list(i) for i in v['position$0']]);print('center',pos.mean(0),'extents',np.ptp(pos,axis=0))
