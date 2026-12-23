"""Compile the isolated book and normal dragon helper resources."""
import importlib.util,json,re,subprocess
from pathlib import Path
from runtime_common import ROOT
plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());CONTENT=Path(plan['content']);GAME=Path(plan['game']);SDK=ROOT.parent/'tools/Reduced_CSDK_13'
spec=importlib.util.spec_from_file_location('dm_book18_compile',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
for key in ('helper_idle_dmx','helper_run_dmx'):
 p=CONTENT/plan[key];doc=dm.load(str(p))
 for e in doc.elements:
  if e.type=='DmeChannelsClip':
   for c in list(e['channels']):
    if c.get('toAttribute')=='scale':e['channels'].remove(c)
 doc.write(str(p),'binary',9)
jobs=[('book_material','models/invoker_rem/invoker_kid_book.vmat',False),('bookmark_material','models/invoker_rem/invoker_bookmark.vmat',False),
 ('helper_skeleton',plan['helper_skeleton'],False),('helper_idle',plan['helper_idle'],False),('helper_run',plan['helper_run'],False),
 ('helper_graph',plan['helper_graph'],False),('helper_model',plan['helper_model'],True),('helper_ui',plan['helper_ui'],True),('loose_book',plan['loose_book_model'],True),('hero_book',plan['hero_model'],True)]
for label,name,shallow in jobs:
 log=ROOT/f'reports/v18_compile_{label}.log'
 args=[str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(CONTENT/name),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow' if shallow else '-f']
 with log.open('w') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace')
 assert r.returncode==0 and not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation|loses value information',text,re.I),(label,str(log))
 assert (GAME/(name+'_c')).is_file(),(label,name)
 print('COMPILED',label,flush=True)
