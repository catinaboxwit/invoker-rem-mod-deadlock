"""Export the actual compiled hero/stock poses for skin and movement comparison."""
import subprocess
from pathlib import Path
from runtime_common import ROOT
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
for tag,vpk,game,out in [('new','reports/v23_review.vpk','staging/v23_review_game/gameinfo.gi','v23_claw_motion.gltf'),('old','dist/young_invoker_rem_0.1.0-runtime-test.22-orbit-fx-book-straps.vpk','staging/v22_review_game/gameinfo.gi','v23_stock_motion.gltf')]:
 with (ROOT/f'reports/v23_export_{tag}.log').open('w') as f:r=subprocess.run([str(CLI),'-i',vpk,'--vpk_filepath','models/heroes_wip/familiar/familiar_wip.vmdl_c','--game',game,'-d','--gltf_export_format','gltf','--gltf_export_materials','--gltf_textures_adapt','--gltf_export_animations','--gltf_compose_additive','--gltf_animation_list','weapon_stand_idle,weapon_run_n,weapon_run_e,weapon_run_s,ability_run_n,item_run_n,shoot_idle','-o','assets/compiled_review/'+out],stdout=f,stderr=subprocess.STDOUT)
 assert r.returncode==0 and (ROOT/'assets/compiled_review'/out).exists();print('EXPORTED',tag,flush=True)
