import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT
p=json.loads((ROOT/'config/runtime_v59_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13'
for i,name in enumerate(p['compile_sources']):
 log=ROOT/f'reports/v59_compile_{i:02}.log'
 with log.open('w') as f:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(Path(p['content'])/name),'-game',str(sdk/'game/citadel'),'-nop4','-fshallow' if name.endswith('.vmdl') else '-f'],stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace');assert r.returncode==0 and '0 failed' in text and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',text,re.I),(name,str(log));assert (Path(p['game'])/(name+'_c')).exists();print('COMPILED',name,flush=True)


