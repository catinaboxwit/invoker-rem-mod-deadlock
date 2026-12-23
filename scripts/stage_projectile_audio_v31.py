"""Stage the hero and directional clips over the complete confirmed test.22 payload."""
import json,re,shutil,subprocess
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries
plan=json.loads((ROOT/'config/runtime_v31_plan.json').read_text());BASE=ROOT/plan['base'];GAME=Path(plan['game']);PAYLOAD=ROOT/'staging/v31_compiled';CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe';base={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')};stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
for n in base:
 p=PAYLOAD/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BASE/n,p)
seeds={plan['hero_model']+'_c'}|{r['override']+'_c' for r in plan['clips']}|{r+'_c' for r in plan['particle_sources']}|set(plan['audio_targets'])|{n+'_c' for n in plan['soundevents']}|set(plan['native_patches']);queue=list(seeds);seen=set();owned=set(base)
for p in BASE.rglob('*vmorf*.vtex_c'):
 rel=p.relative_to(BASE).as_posix()
 if (GAME/rel).is_file() and p.read_bytes()!=(GAME/rel).read_bytes():seeds.add(rel)
queue=list(seeds)
while queue:
 n=queue.pop()
 if n in seen:continue
 seen.add(n)
 if n not in seeds and (n in base or n.lower() in stock):continue
 source=GAME/n;assert source.is_file(),n;p=PAYLOAD/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,p);owned.add(n);text=subprocess.check_output([str(CLI),'-i',str(source)],encoding='utf8');queue.extend(p+'_c' for p in re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',text,re.M))
assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()}==owned
assert not any(p.endswith('.vnmskel_c') and p not in base for p in owned)
pack(PAYLOAD,ROOT/'reports/v31_review.vpk');review=ROOT/'staging/v31_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v22_review_game/gameinfo.gi').read_text().replace('v22_compiled','v31_compiled'))
(ROOT/'reports/v31_staging.json').write_text(json.dumps({'resources':sorted(owned),'changed':sorted(seeds),'resource_count':len(owned)},indent=2));print('STAGED',len(owned),'resources')
