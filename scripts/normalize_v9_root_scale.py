"""Remove unit-conversion scale accidentally emitted as animated root scale."""
import json,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('dmxdata',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
p=json.loads((Path(sys.argv[sys.argv.index('--plan')+1]) if '--plan' in sys.argv else ROOT/'config/runtime_v9_plan.json').read_text())
for name in sorted({r['dmx'] for r in p['clips']}):
 f=Path(p['content'])/name;d=dm.load(str(f))
 for e in d.elements:
  if e.type=='DmeChannelsClip':
   for c in list(e['channels']):
    if c.get('toAttribute')=='scale':
     target=c['toElement']
     if 'scale' in target:target['scale']=1.
     e['channels'].remove(c)
 d.write(str(f),'binary',9)
print('NORMALIZED',len({r['dmx'] for r in p['clips']}),'animation sources; scene units remain baked into translations')
