"""Isolate the gaze-only clip edit; preserve the patched Test.25 hero verbatim."""
import json,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3,save
p=json.loads((ROOT/'config/runtime_v25_plan.json').read_text());old=dict(p);p['version']='0.1.0-runtime-test.26-book-gaze';p['base']='staging/v25_compiled';p['content']=p['content'].replace('invoker_rem_book25','invoker_rem_book26');p['game']=p['game'].replace('invoker_rem_book25','invoker_rem_book26');shutil.copytree(old['content'],p['content'],dirs_exist_ok=True);shutil.copytree(old['game'],p['game'],dirs_exist_ok=True)
for row in p['clips']:
 row['dmx']='models/invoker_rem/book26/'+row['name']+'.dmx';doc=parse_kv3((Path(p['content'])/row['override']).read_text());doc['m_sourceFilename']=row['dmx'];save(Path(p['content'])/row['override'],doc)
(ROOT/'config/runtime_v26_plan.json').write_text(json.dumps(p,indent=2));print('PREPARED gaze-only addon; Test.25 hero retained')
