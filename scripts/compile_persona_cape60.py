"""Compile only the isolated new material and hero; never install."""
import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT
p=json.loads((ROOT/'config/runtime_v60_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13'
for label,name in [('material',p['cape_material']),('hero',p['hero_model'])]:
 log=ROOT/f'reports/build60/compile_{label}.log'
 with log.open('w') as f:
  result=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(Path(p['content'])/name),'-game',str(sdk/'game/citadel'),'-nop4','-f' if label=='material' else '-fshallow'],stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace')
 assert result.returncode==0 and '0 failed' in text and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',text,re.I),(label,str(log),text[-5000:])
 assert (Path(p['game'])/(name+'_c')).exists()
 print('COMPILED',label,flush=True)
