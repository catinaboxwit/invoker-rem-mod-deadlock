"""Isolate the book-drag/held-orbs/normal-dragon-helper experiment."""
import json,shutil
from pathlib import Path
from runtime_common import ROOT
SDK=ROOT.parent/'tools/Reduced_CSDK_13';content=SDK/'content/citadel_addons/invoker_rem_book18';game=SDK/'game/citadel_addons/invoker_rem_book18'
source=SDK/'content/citadel_addons/invoker_rem_shot16'
if not content.exists():shutil.copytree(source,content)
for f in (ROOT/'staging/v17_compiled').rglob('*_c'):
 p=game/f.relative_to(ROOT/'staging/v17_compiled');p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,p)
plan={'version':'0.1.0-runtime-test.18-book-dragon-helper','content':str(content),'game':str(game),
 'hero_model':'models/heroes_wip/familiar/familiar_wip.vmdl','hero_dmx':'models/invoker_rem/invoker_rem_body.dmx',
 'helper_model':'models/abilities/familiar/familiar_helper_npc.vmdl','helper_ui':'models/heroes_wip/familiar/helper/familiar_helper_hero_select.vmdl',
 'helper_dmx':'models/invoker_rem/book18/dragon_helper.dmx','helper_skeleton':'models/invoker_rem/book18/dragon_helper.vnmskel',
 'helper_graph':'animgraphs/invoker_rem/book18/dragon_helper.vnmgraph',
 'helper_idle':'models/invoker_rem/book18/dragon_idle.vnmclip','helper_run':'models/invoker_rem/book18/dragon_run.vnmclip',
 'helper_idle_dmx':'models/invoker_rem/book18/anims/dragon_idle.dmx','helper_run_dmx':'models/invoker_rem/book18/anims/dragon_run.dmx',
 'loose_book_model':'models/heroes_wip/familiar/familiar_pillow.vmdl','loose_book_dmx':'models/invoker_rem/book18/closed_book_loose.dmx',
 'source_animations':['forge_spirit_idle','forge_spirit_run'],'base':'staging/v17_compiled','live_game_tested':False}
(ROOT/'config/runtime_v18_plan.json').write_text(json.dumps(plan,indent=2));print('PREPARED',content)
