import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from v23_native import dm,hierarchy,worlds
p=json.loads(Path('config/runtime_v24_plan.json').read_text());d=dm.load(str(Path(p['content'])/p['native_case_dmx']));m=next(e for e in d.elements if e.type=='DmeModel');print('model',dict(m['transform']))
for e in d.elements:
 if e.type=='DmeDag':print('dag',e.name,dict(e['transform']))
j,par=hierarchy(m);print('p1native',worlds(j,par)['pillow_1']);print('jointTransforms',m.keys())
g=json.load(open('assets/compiled_review/v24_open_book.gltf'));print('skins',[(s.get('skeleton'),len(s['joints'])) for s in g['skins']])
