"""Isolate the existing book/hero sources for garment/neck restoration."""
import json,shutil
from pathlib import Path
from runtime_common import ROOT
SDK=ROOT.parent/'tools/Reduced_CSDK_13';old=json.loads((ROOT/'config/runtime_v18_plan.json').read_text())
content=SDK/'content/citadel_addons/invoker_rem_garments21';game=SDK/'game/citadel_addons/invoker_rem_garments21'
if not content.exists():shutil.copytree(Path(old['content']),content)
for file in (ROOT/'staging/v18_compiled').rglob('*_c'):
 target=game/file.relative_to(ROOT/'staging/v18_compiled');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
plan=dict(old,version='0.1.0-runtime-test.21-garments-neck',content=str(content),game=str(game),base='staging/v20_full_persona_voices')
(ROOT/'config/runtime_v21_plan.json').write_text(json.dumps(plan,indent=2));print('PREPARED',content)
