import json,subprocess
from pathlib import Path
root=Path.cwd();args=['tools/cli/Source2Viewer-CLI.exe','-i','reports/v33_review.vpk','--vpk_filepath','models/heroes_wip/familiar/familiar_wip.vmdl_c','--game','staging/v33_review_game/gameinfo.gi','-d','--gltf_export_format','gltf','--gltf_export_materials','--gltf_textures_adapt','--gltf_export_animations','--gltf_compose_additive','--gltf_animation_list','weapon_stand_idle,weapon_stand_idle_long,weapon_to_occ_idle,out_of_combat_stand_idle,weapon_run_n,weapon_run_e,weapon_run_s,weapon_run_w,ability_stand_idle,ability_run_n,item_run_n,jump_ground,in_air_loop_apex,dash_ground,ability_stand_cast,melee_quick_1,double_jump,shoot_idle,crouch_turn_left,crouch_turn_right,weapon_crouch_idle,weapon_crouch_run_n','-o','assets/compiled_review/v33_open_book.gltf']
with Path('reports/v33_export.log').open('w') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
assert r.returncode==0
print('EXPORTED')
