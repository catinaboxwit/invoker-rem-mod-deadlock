import sys,json,hashlib
from pathlib import Path
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
folder=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\addons');mods=json.loads((folder/'.dmm.json').read_text())['mods'];hero='models/heroes_wip/familiar/familiar_wip.vmdl_c';hits=[]
for mod,info in mods.items():
 if not info['enabled']:continue
 for name in info['currentVpks']:
  f=folder/name;index=entries(f)
  if hero in index:
   blob=read_entry(f,index[hero]);hits.append({'mod':mod,'vpk':name,'original':info['originalVpkNames'],'sha256':hashlib.sha256(blob).hexdigest(),'hero_matches56':blob==(ROOT/'staging/v56_compiled'/hero).read_bytes()})
print(json.dumps(hits,indent=2));(ROOT/'reports/v57_installed_hero.json').write_text(json.dumps(hits,indent=2))
