"""Recover the Rem graph tree and inventory actual runtime node/clip bindings."""
import collections
import json
import re
import subprocess
from pathlib import Path
from facial_data import parse_kv3
ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
VPK=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')
OUT=ROOT/'assets/rem/runtime_graphs'
OUT.mkdir(parents=True,exist_ok=True)
queue=['animgraphs/animgraph2/hero/hero.vnmgraph+familiar.vnmgraph','animgraphs/animgraph2/hero/hero_ui.vnmgraph+familiar.vnmgraph']
seen={}
def walk(value):
    if isinstance(value,dict):
        yield value
        for child in value.values():yield from walk(child)
    elif isinstance(value,list):
        for child in value:yield from walk(child)
while queue:
    path=queue.pop(0)
    if path in seen:continue
    destination=OUT/Path(path).name
    if not destination.exists():
        run=subprocess.run([str(CLI),'-i',str(VPK),'-f',path+'_c','-d','-o',str(destination)],capture_output=True,text=True,encoding='utf-8',errors='replace')
        if not destination.exists():raise RuntimeError(path+'\n'+run.stdout[-1500:]+run.stderr[-1500:])
    doc=parse_kv3(destination.read_text(encoding='utf-8-sig'))
    nodes=list(walk(doc))
    refs=[]
    for node in nodes:
        for key,value in node.items():
            if isinstance(value,str) and ('.vnmclip' in value or '.vnmgraph' in value):
                refs.append({'key':key,'path':value,'node':node.get('_class','')})
                if '.vnmgraph' in value and ('familiar' in value):queue.append(value)
    seen[path]={'file':str(destination.relative_to(ROOT)),
                'classes':dict(collections.Counter(n['_class'] for n in nodes if '_class' in n)),
                'references':refs,
                'nodes':[n for n in nodes if n.get('_class') and any(s in n['_class'] for s in ('Clip','Variation','Selector','Face','Morph','Material','Event','FloatSelector'))]}
    print('RECOVERED',Path(path).name,len(nodes),'records',len(refs),'references',flush=True)
(ROOT/'reports/runtime_graph_inventory.json').write_text(json.dumps(seen,indent=2))
print('GRAPH TREE',len(seen),'documents')
