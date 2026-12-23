import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from v23_native import dm
p=json.loads(Path('config/runtime_v24_plan.json').read_text());d=dm.load(str(Path(p['content'])/p['native_case_dmx']));m=next(e for e in d.elements if e.type=='DmeModel');print('axis',dict(m['axisSystem']));print('base names',[(e.name,list(e['position'])) for e in m['baseStates'][0]['transforms']])
