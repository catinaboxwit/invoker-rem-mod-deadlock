"""Start from test.22 motion and preserve test.23's independently fitted claw."""
import json,shutil
from pathlib import Path
from runtime_common import ROOT
old=json.loads((ROOT/'config/runtime_v23_plan.json').read_text());SDK=ROOT.parent/'tools/Reduced_CSDK_13';CONTENT=SDK/'content/citadel_addons/invoker_rem_book24';GAME=SDK/'game/citadel_addons/invoker_rem_book24'
if not CONTENT.exists():shutil.copytree(Path(old['content']),CONTENT)
for p in (ROOT/'staging/v22_compiled').rglob('*_c'):
 t=GAME/p.relative_to(ROOT/'staging/v22_compiled');t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,t)
for n in [old['hero_model']+'_c','models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c']:
 shutil.copy2(ROOT/'staging/v23_compiled'/n,GAME/n)
plan=dict(old,version='0.1.0-runtime-test.24-open-book-idle',content=str(CONTENT),game=str(GAME),base='staging/v22_compiled',hero_dmx=old['hero_dmx'],native_case_dmx='models/invoker_rem/book24/opening_book.dmx',clips=[{'name':n,'override':f'models/heroes_wip/familiar/clips/{n}.vnmclip','dmx':f'models/invoker_rem/book24/{n}.dmx'} for n in ('weapon_to_occ_idle','out_of_combat_stand_idle')],guide_bone='tail_8',guide_target='tail_7',opening_delay_seconds=.5,source_book_frames=[57,75],opening_duration_seconds=.6,morph_steps=8)
(ROOT/'config/runtime_v24_plan.json').write_text(json.dumps(plan,indent=2));print('PREPARED test.22 movement rollback with test.23 hand; two book idle slots')
