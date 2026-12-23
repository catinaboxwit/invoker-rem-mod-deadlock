"""Compile the independent idle/orbit models, effects and attachment hooks."""
import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT
plan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());fx=json.loads((ROOT/'config/v22_orbit_fx.json').read_text());CONTENT=Path(plan['content']);GAME=Path(plan['game']);SDK=ROOT.parent/'tools/Reduced_CSDK_13'
paths=fx['model_paths']+[p for p in fx['seeds'] if p.endswith('.vpcf')]+[plan['helper_model'],plan['hero_model']]
for i,p in enumerate(paths):
 log=ROOT/f'reports/v22_fx_compile_{i:02}.log'
 with log.open('w') as f:run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(CONTENT/p),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow' if p.endswith('.vmdl') else '-f'],stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace');assert run.returncode==0 and '0 failed' in text and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',text,re.I),(p,str(log));assert (GAME/(p+'_c')).is_file()
 print('COMPILED',p,flush=True)
