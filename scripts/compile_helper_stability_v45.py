import json,re,subprocess,shutil
from pathlib import Path
from runtime_common import ROOT
p=json.loads((ROOT/'config/runtime_v45_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13';log=ROOT/'reports/v45_compile_helper.log'
with log.open('w') as f:run=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(Path(p['content'])/p['helper_graph']),'-game',str(sdk/'game/citadel'),'-nop4','-fshallow'],stdout=f,stderr=subprocess.STDOUT)
text=log.read_text(errors='replace');assert run.returncode==0 and '0 failed' in text and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',text,re.I),str(log)
payload=ROOT/p['payload'];shutil.copytree(ROOT/p['base'],payload,dirs_exist_ok=True);name=p['helper_graph']+'_c';shutil.copy2(Path(p['game'])/name,payload/name);print('COMPILED / STAGED helper graph only')
