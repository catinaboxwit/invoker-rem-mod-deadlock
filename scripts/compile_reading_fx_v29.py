"""Compile the opening model and two stock-contract idle clips."""
import json,re,subprocess,sys
from pathlib import Path
from runtime_common import ROOT
plan=json.loads((ROOT/'config/runtime_v29_plan.json').read_text());CONTENT=Path(plan['content']);GAME=Path(plan['game']);SDK=ROOT.parent/'tools/Reduced_CSDK_13';audio=[a['wav'] for a in json.loads((ROOT/'config/v29_attack_audio.json').read_text())['mapping']];jobs=audio if '--audio-only' in sys.argv else [plan['hero_model']]+[r['override'] for r in plan['clips']]+([] if '--pose-only' in sys.argv else plan['particle_sources'])+audio+plan['soundevents']
for i,p in enumerate(jobs):
 log=ROOT/f'reports/v29_compile_{i:02}.log'
 with log.open('w') as f:r=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(CONTENT/p),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow' if p.endswith('.vmdl') else '-f'],stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace');assert r.returncode==0 and '0 failed' in text and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',text,re.I),(p,str(log));assert (GAME/(p.removesuffix('.wav')+'.vsnd_c' if p.endswith('.wav') else p+'_c')).is_file();print('COMPILED',p,flush=True)
