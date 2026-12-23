"""Isolate the confirmed test.22 baseline for fingers and locomotion only."""
import json,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3
SDK=ROOT.parent/'tools/Reduced_CSDK_13';old=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());CONTENT=SDK/'content/citadel_addons/invoker_rem_claw23';GAME=SDK/'game/citadel_addons/invoker_rem_claw23'
if not CONTENT.exists():shutil.copytree(Path(old['content']),CONTENT)
for p in (ROOT/'staging/v22_compiled').rglob('*_c'):
 target=GAME/p.relative_to(ROOT/'staging/v22_compiled');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
doc=parse_kv3((CONTENT/old['hero_model']).read_text());hero_source=next(n for n in doc['rootNode']['children'] if n['_class']=='RenderMeshList')['children'][0]['filename']
clips=[]
for family in ('weapon','ability','item'):
 for direction in ('n','ne','e','se','s','sw','w','nw'):
  name=f'{family}_run_{direction}';clips.append({'name':name,'override':f'models/heroes_wip/familiar/clips/{name}.vnmclip','dmx':f'models/invoker_rem/claw23/{name}.dmx'})
source=SDK/'content/citadel_addons/invoker_rem_v10/models/heroes_wip/familiar'
for n in ('familiar.vnmskel','familiar.dmx'):shutil.copy2(source/n,CONTENT/'models/heroes_wip/familiar'/n)
plan=dict(old,version='0.1.0-runtime-test.23-persona-claw-movement',content=str(CONTENT),game=str(GAME),base='staging/v22_compiled',hero_source_before=hero_source,hero_dmx='models/invoker_rem/claw23/body_independent_fingers.dmx',clips=clips)
(ROOT/'config/runtime_v23_plan.json').write_text(json.dumps(plan,indent=2));print('PREPARED',len(clips),'directional clips; no center/standing or graph replacements')
