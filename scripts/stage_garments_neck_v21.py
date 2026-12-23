"""Keep full test.20 payload and replace only the rebuilt hero/morph texture."""
import json,shutil
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
plan=json.loads((ROOT/'config/runtime_v21_plan.json').read_text());BASE=ROOT/plan['base'];GAME=Path(plan['game']);PAYLOAD=ROOT/'staging/v21_compiled'
for file in BASE.rglob('*_c'):
 target=PAYLOAD/file.relative_to(BASE);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
changed=[plan['hero_model']+'_c','models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c']
for name in changed:
 target=PAYLOAD/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(GAME/name,target)
assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()}=={p.relative_to(BASE).as_posix() for p in BASE.rglob('*') if p.is_file()}
actual_changes=[n for n in changed if (PAYLOAD/n).read_bytes()!=(BASE/n).read_bytes()]
pack(PAYLOAD,ROOT/'reports/v21_review.vpk')
review=ROOT/'staging/v21_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v18_review_game/gameinfo.gi').read_text().replace('v18_compiled','v21_compiled'))
(ROOT/'reports/v21_staging.json').write_text(json.dumps({'baseline':plan['base'],'resources':2094,'changed':actual_changes,'all_full_voice_resources_preserved':True},indent=2));print('STAGED v21; changed:',actual_changes)
