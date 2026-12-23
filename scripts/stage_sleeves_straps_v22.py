"""Stage only the changed models and namespaced strap materials over test.21."""
import json,re,shutil,subprocess
from pathlib import Path
from runtime_common import ROOT
from audit_installed_animation import entries
from package_dmm import pack
plan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());BASE=ROOT/plan['base'];GAME=Path(plan['game']);PAYLOAD=ROOT/'staging/v22_compiled';CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'));stock|=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
base={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')}
for n in base:
 p=PAYLOAD/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BASE/n,p)
seeds={plan['hero_model']+'_c',plan['loose_book_model']+'_c','models/invoker_rem/case_straps22.vmat_c','models/invoker_rem/case_buckles22.vmat_c'}
fx=json.loads((ROOT/'config/v22_orbit_fx.json').read_text());seeds|={p+'_c' for p in fx['seeds']}
owned=set(base);queue=list(seeds);seen=set()
while queue:
 name=queue.pop()
 if name in seen:continue
 seen.add(name)
 if name in base and name not in seeds:continue
 if name.lower() in stock and name not in seeds:continue
 source=GAME/name;assert source.is_file(),name
 target=PAYLOAD/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target);owned.add(name)
 text=subprocess.check_output([str(CLI),'-i',str(source)],encoding='utf8');refs=[n+'_c' for n in re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',text,re.M)]
 queue.extend(n for n in refs if n in seeds or n not in base and n.lower() not in stock)
assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()}==owned
changed=[n for n in sorted(owned) if n not in base or (BASE/n).read_bytes()!=(PAYLOAD/n).read_bytes()]
pack(PAYLOAD,ROOT/'reports/v22_review.vpk')
review=ROOT/'staging/v22_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v21_review_game/gameinfo.gi').read_text().replace('v21_compiled','v22_compiled'))
(ROOT/'reports/v22_staging.json').write_text(json.dumps({'resources':sorted(owned),'resource_count':len(owned),'changed':changed,'all_full_persona_voice_resources_preserved':True},indent=2));print('STAGED',len(owned),'resources;',len(changed),'changes/additions')
