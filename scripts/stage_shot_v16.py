"""Stage only the weight model and one additive firing clip plus its generated companion."""
import json,re,shutil,subprocess
from pathlib import Path
from runtime_common import ROOT
plan=json.loads((ROOT/'config/runtime_v16_plan.json').read_text());game=Path(plan['game'])
BASE=ROOT/'staging/v15_compiled';PAYLOAD=ROOT/'staging/v16_compiled';CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
MODEL='models/heroes_wip/familiar/familiar_wip.vmdl_c'
assert json.loads((ROOT/'reports/v16_compile_audit.json').read_text())['passed']
base={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')};new={plan['clip_override']+'_c'};queue=list(new)
while queue:
    path=queue.pop();raw=subprocess.check_output([str(CLI),'-i',str(game/path)],encoding='utf8')
    for ref in re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M):
        child=ref+'_c'
        if ref.startswith('models/heroes_wip/familiar/clips/shoot_idle') and child not in new:
            assert (game/child).exists(),child
            new.add(child);queue.append(child)
assert new=={'models/heroes_wip/familiar/clips/shoot_idle.vnmclip_c','models/heroes_wip/familiar/clips/shoot_idle.vnmclip+non_additive.vnmclip_c'},new
owned=base|new
if PAYLOAD.exists():assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')}<=owned
for name in owned:
    target=PAYLOAD/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2((game if name in new or name==MODEL else BASE)/name,target)
for name in base-{MODEL}:assert (BASE/name).read_bytes()==(PAYLOAD/name).read_bytes(),name
review=ROOT/'staging/v16_review_game';review.mkdir(parents=True,exist_ok=True)
(review/'gameinfo.gi').write_text((ROOT/'staging/v15_review_game/gameinfo.gi').read_text().replace('v15_compiled','v16_compiled'))
(ROOT/'reports/v16_staged_resources.json').write_text(json.dumps({'base':sorted(base),'added':sorted(new),'changed':[MODEL],'compiled_resources':len(owned)},indent=2))
print('STAGED',len(owned),'resources; added only',sorted(new))
