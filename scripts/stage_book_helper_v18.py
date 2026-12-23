"""Stage only the experiment's models, own helper animation tree and dependencies."""
import hashlib,json,re,shutil,subprocess
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries
plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());GAME=Path(plan['game']);BASE=ROOT/plan['base'];PAYLOAD=ROOT/'staging/v18_compiled';CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))
base={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')}
seeds={plan[k]+'_c' for k in ('hero_model','helper_model','helper_ui','loose_book_model','helper_skeleton','helper_graph','helper_idle','helper_run')}
seeds|={'models/invoker_rem/invoker_kid_book.vmat_c','models/invoker_rem/invoker_bookmark.vmat_c'}
owned=set(base);changes=set();queue=list(seeds);seen=set()
for name in base:
 out=PAYLOAD/name;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BASE/name,out)
while queue:
 name=queue.pop()
 if name in seen:continue
 seen.add(name);src=GAME/name
 if name not in seeds and name not in base and name.lower() in stock:continue
 if name in base and name not in seeds and not name.endswith('_vmorf.vtex_c'):
  # The compiler may refresh cached source-side materials while building the
  # new meshes. Keep the previously tested character, dragon and orb shading.
  continue
 if not src.is_file():
  assert name.lower() in stock,name
  continue
 out=PAYLOAD/name;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out);owned.add(name)
 if name not in base or out.read_bytes()!=(BASE/name).read_bytes():changes.add(name)
 raw=subprocess.check_output([str(CLI),'-i',str(src)],encoding='utf8')
 refs=[r+'_c' for r in re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)]
 queue.extend(r for r in refs if (GAME/r).is_file() or r.lower() not in stock)
previous=ROOT/'reports/v18_staged_resources.json'
previous_owned=set(json.loads(previous.read_text())['resources']) if previous.exists() else set()
for name in previous_owned-owned:
 stale=(PAYLOAD/name).resolve();assert stale.is_relative_to(PAYLOAD.resolve());stale.unlink(missing_ok=True)
assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')}==owned
assert not any(n.endswith('familiar.vnmskel_c') or n.startswith('models/heroes_wip/familiar/helper/clips/') for n in changes)
# All stock/helper sampling resources are private namespace references; there
# is no replacement of the hero's or original helper's sampling skeleton.
for n in changes:
 if n.endswith('.vnmskel_c'):assert n==plan['helper_skeleton']+'_c',n
review=ROOT/'staging/v18_review_game';review.mkdir(parents=True,exist_ok=True)
(review/'gameinfo.gi').write_text((ROOT/'staging/v16_review_game/gameinfo.gi').read_text().replace('v16_compiled','v18_compiled'))
pack(PAYLOAD,ROOT/'reports/v18_review.vpk')
report={'resources':sorted(owned),'changed_or_added':sorted(changes),'base_resource_count':len(base),'base_unchanged':sorted(base-changes),'resource_count':len(owned)}
(ROOT/'reports/v18_staged_resources.json').write_text(json.dumps(report,indent=2));print('STAGED',len(owned),'resources; changes/additions:',*sorted(changes),sep='\n')
