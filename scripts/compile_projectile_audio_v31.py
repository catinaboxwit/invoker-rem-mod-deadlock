import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT
p=json.loads((ROOT/'config/runtime_v31_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13';jobs=[p['hero_model']]+p['particle_sources']+p['audio_sources']+p['soundevents']
for i,n in enumerate(jobs):
 log=ROOT/f'reports/v31_compile_{i:02}.log'
 with log.open('w') as f:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(Path(p['content'])/n),'-game',str(sdk/'game/citadel'),'-nop4','-fshallow' if n.endswith('.vmdl') else '-f'],stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace');assert r.returncode==0 and '0 failed' in text and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',text,re.I),(n,str(log));target=n.removesuffix('.wav')+'.vsnd_c' if n.endswith('.wav') else n+'_c';assert (Path(p['game'])/target).is_file();print('COMPILED',n,flush=True)
