"""Compile posture clips while retaining native clip metadata."""
import hashlib,json,re,subprocess,sys
from runtime_common import parse_kv3,save
from native_clip_metadata_v32 import graft
from pathlib import Path
from runtime_common import ROOT
plan=json.loads((ROOT/'config/runtime_v33_plan.json').read_text());CONTENT=Path(plan['content']);GAME=Path(plan['game']);SDK=ROOT.parent/'tools/Reduced_CSDK_13'
jobs=[r['override'] for r in plan['clips']]
start=int(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1].isdigit() else 0
changed=None
if '--changed' in sys.argv:
 before=json.loads((ROOT/'reports/v33_first_authored_hashes.json').read_text())
 changed={r['name'] for r in plan['clips'] if hashlib.sha256((CONTENT/r['dmx']).read_bytes()).hexdigest()!=before[r['name']]}
 print('RECOMPILE',sorted(changed),flush=True)
for i,p in enumerate(jobs):
 if i<start:continue
 row=plan['clips'][i]
 if changed is not None and row['name'] not in changed:continue
 spec=parse_kv3((CONTENT/p).read_text());spec['m_eventTracks']=[];save(CONTENT/p,spec)
 log=ROOT/f'reports/v33_compile_{i:02}.log'
 with log.open('w') as f:r=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(CONTENT/p),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow' if p.endswith('.vmdl') else '-f'],stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace');assert r.returncode==0 and '0 failed' in text and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',text,re.I),(p,str(log));assert (GAME/(p+'_c')).is_file();meta=graft(row['original_compiled'],GAME/(p+'_c'));print('COMPILED',p,'native events',meta['native_event_count'],flush=True)
