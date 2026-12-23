import sys,subprocess,json
from pathlib import Path
sys.path.insert(0,'scripts');from runtime_common import ROOT;from audit_installed_animation import entries,read_entry
ref=ROOT/'assets/v24_reference';ref.mkdir(exist_ok=True);cli=ROOT/'tools/cli/Source2Viewer-CLI.exe'
for tag,vpk,names in [('dota',Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk'),['models/heroes/invoker_kid/invoker_kid_book.vmdl_c']),('deadlock',Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),[f'models/heroes_wip/familiar/clips/{n}.vnmclip_c' for n in ['weapon_stand_idle','weapon_stand_idle_long','out_of_combat_stand_idle','weapon_to_occ_idle']])]:
 idx=entries(vpk)
 for n in names:
  p=ref/tag/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(read_entry(vpk,idx[n]));out=str(p).removesuffix('_c');r=subprocess.run([str(cli),'-i',str(p),'-d','-o',out],capture_output=True);assert r.returncode==0
 print(tag,'extracted')
