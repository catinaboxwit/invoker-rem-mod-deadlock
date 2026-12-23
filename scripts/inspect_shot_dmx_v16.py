import importlib.util
from pathlib import Path
from runtime_common import ROOT
spec=importlib.util.spec_from_file_location('dm',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
base=ROOT.parent/'tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_shot16/models/invoker_rem/v16'
for path in (base/'shoot_persona_overlay.dmx',base/'shoot_bind_reference.dmx',ROOT/'assets/rem/v9_clip_templates/shoot_idle.dmx'):
 d=dm.load(str(path));print(path.name)
 for e in d.elements:
  if e.type=='DmeChannelsClip':
   for c in e['channels']:
    target=c['toElement']
    if target.name in ('pelvis','weaponHand_L','arm_upper_R'):
     print(target.name,c['toAttribute'],c['log']['layers'][0]['values'][:3])
  if e.type=='DmeTransform' and e.name in ('pelvis','weaponHand_L','arm_upper_R'):print('rest',e.name,dict(e))
