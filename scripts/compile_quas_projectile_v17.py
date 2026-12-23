"""Compile the Quas particle port without rebuilding any character resources."""
import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT
SDK=ROOT.parent/'tools/Reduced_CSDK_13';plan=json.loads((ROOT/'config/runtime_v17_plan.json').read_text());content=Path(plan['content']);game=Path(plan['game'])
sources=plan['custom_particles']+list(plan['tracer_visual_adapters'])+[plan[k] for k in ('muzzle','impact')]
for i,name in enumerate(sources):
 log=ROOT/f'reports/v17_compile_particle_{i:02}.log'
 with log.open('w') as f:
  r=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(content/name),'-game',str(SDK/'game/citadel'),'-nop4','-f'],stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace')
 assert r.returncode==0 and not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation|loses value information|Unable to find resource',text,re.I),(name,str(log))
 assert (game/(name+'_c')).is_file(),name
 print('COMPILED',name,flush=True)
print('ALL',len(sources),'particle sources compiled')
