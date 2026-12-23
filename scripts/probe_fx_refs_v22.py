import sys,json,subprocess,re
from pathlib import Path
sys.path.insert(0,'scripts');from runtime_common import ROOT
stage=json.loads(Path('reports/v22_staging.json').read_text())
for n in stage['changed']:
 raw=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(ROOT/'staging/v22_compiled'/n)],encoding='utf8');refs=re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
 bad=[p for p in refs if p.startswith(('particles/units/heroes/','models/heroes/invoker_kid/','materials/default/')) or 'no_material' in p]
 if bad:print(n,bad)
