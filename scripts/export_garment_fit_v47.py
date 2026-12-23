import subprocess,json
from pathlib import Path
from runtime_common import ROOT
p=json.loads((ROOT/'config/runtime_v47_plan.json').read_text());anims='dash_ground,in_air_loop_apex,jump_ground,double_jump,crouch_turn_left,item_run_n,weapon_crouch_run_n,weapon_run_s,weapon_run_n,weapon_run_w,weapon_run_e,ability_run_n,weapon_stand_idle,weapon_crouch_idle,out_of_combat_stand_idle,weapon_to_occ_idle,weapon_stand_idle_long,ability_stand_idle,ability_stand_cast,melee_quick_1,shoot_idle';out=ROOT/'assets/compiled_review/v47_garment_fit.gltf'
with (ROOT/'reports/v47_export.log').open('w') as f:r=subprocess.run([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(ROOT/'reports/v47_review.vpk'),'--vpk_filepath',p['hero_model']+'_c','--game',str(ROOT/'staging/v47_review_game/gameinfo.gi'),'-d','--gltf_export_format','gltf','--gltf_export_materials','--gltf_textures_adapt','--gltf_export_animations','--gltf_compose_additive','--gltf_animation_list',anims,'-o',str(out)],stdout=f,stderr=subprocess.STDOUT)
assert r.returncode==0 and out.exists();print('EXPORTED compiled clothing and 21 pose clips')
