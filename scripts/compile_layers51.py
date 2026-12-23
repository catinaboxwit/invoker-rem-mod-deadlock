import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT
p=json.loads((ROOT/'config/runtime_v51_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13';log=ROOT/'reports/v51_compile_hero.log'
with log.open('w') as f:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(Path(p['content'])/p['hero_model']),'-game',str(sdk/'game/citadel'),'-nop4','-fshallow'],stdout=f,stderr=subprocess.STDOUT)
text=log.read_text(errors='replace');assert r.returncode==0 and '0 failed' in text and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',text,re.I),str(log);print('COMPILED clothing-weight candidate')
