"""Correct source windows without compressing whole multi-cycle sequences."""
import copy,json,shutil
from pathlib import Path
from runtime_common import ROOT
old=json.loads((ROOT/'config/runtime_v9_plan.json').read_text());p=copy.deepcopy(old)
p.update(content=str(ROOT.parent/'tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_v10'),game=str(ROOT.parent/'tools/Reduced_CSDK_13/game/citadel_addons/invoker_rem_v10'),version='0.1.0-runtime-test.10',build_tag='v10',report_prefix='runtime_test10',namespace='v10',review_stub='v10_persona_motion',payload='staging/v10_compiled',stability_mode=True)
shutil.copytree(Path(old['content']),Path(p['content']),dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.vnmclip','*.vnmgraph','*.dmx'))
# Compiler sampling source only; never packaged.
dest=Path(p['content'])/'models/heroes_wip/familiar/familiar.dmx';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(Path(old['content'])/'models/heroes_wip/familiar/familiar.dmx',dest)
for r in p['clips']:
 r['override']=r['override'].replace('/v9/','/v10/')
 if r['action'].startswith('Invoker_Run_'):
  r['action']='Invoker_Run_01';r['source_policy']='single_stride';r['source_start']=0.;r['source_end']=32.;r['cyclic']=True
 elif 'Idle' in r['action']:
  r['source_policy']='native_rate';r['source_start']=0.;r['source_end']=round(r['duration']*30);r['cyclic']=True
 elif r['action'].startswith('Invoker_Ranged_'):
  r['source_policy']='native_rate';r['source_start']=0.;r['source_end']=round(r['duration']*30);r['cyclic']=False
 else:
  r['source_policy']='jump_burst';r['active_duration']=.65;r['cyclic']=False
 name=f'{r["action"]}_{r["frames"]}_{round(r["fps"],4)}'.replace('.','_');r['dmx']=f'models/invoker_rem/v10/{name}.dmx'
 # Reuse the verified original descriptor properties/events, replacing DMX only.
 from runtime_common import parse_kv3,save
 template=Path(old['content'])/r['override'].replace('/v10/','/v9/')
 d=parse_kv3(template.read_text());d['m_sourceFilename']=r['dmx'];save(Path(p['content'])/r['override'],d)
p.pop('leaf_graphs',None);p['run_variant_selection']='One synchronized Persona stride across all directions while verifying stability; five other variants preserved.'
(ROOT/'config/runtime_v10_plan.json').write_text(json.dumps(p,indent=2));print('PREPARED v10:',len({r['dmx'] for r in p['clips']}),'source windows; long sequences no longer compressed whole')
