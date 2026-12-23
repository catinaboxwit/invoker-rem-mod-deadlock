import subprocess
from pathlib import Path
cli=Path('tools/cli/Source2Viewer-CLI.exe');root=Path('assets/v24_reference/deadlock/models/heroes_wip/familiar/clips')
for n in ['weapon_stand_idle','weapon_stand_idle_long','weapon_to_occ_idle','out_of_combat_stand_idle']:
 r=subprocess.run([str(cli),'-i',str(root/(n+'.vnmclip_c')),'--game','staging/v22_review_game/gameinfo.gi','-d','-o',str(root/(n+'.vnmclip'))],capture_output=True);print(n,r.returncode,(root/(n+'.dmx')).exists())
