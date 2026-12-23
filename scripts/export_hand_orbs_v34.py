import subprocess,concurrent.futures
from pathlib import Path
root=Path.cwd();cli=root/'tools/cli/Source2Viewer-CLI.exe';jobs=[('hero','models/heroes_wip/familiar/familiar_wip.vmdl_c','v34_open_book.gltf','weapon_stand_idle,weapon_stand_idle_long,weapon_to_occ_idle,out_of_combat_stand_idle,weapon_run_n,weapon_run_e,weapon_run_s,weapon_run_w,weapon_crouch_idle,weapon_crouch_run_n,crouch_turn_left,ability_stand_idle,ability_run_n,item_run_n,jump_ground,in_air_loop_apex,dash_ground,ability_stand_cast,melee_quick_1,double_jump,shoot_idle'),('loose','models/heroes_wip/familiar/familiar_pillow.vmdl_c','v34_loose_book.gltf',None)]+[(n,f'models/invoker_rem/hand22/orb_{n}.vmdl_c',f'v34_orb_{n}.gltf',None) for n in ['quas','wex','exort']]
def export(job):
 tag,path,out,anims=job;args=[str(cli),'-i','reports/v34_review.vpk','--vpk_filepath',path,'--game','staging/v34_review_game/gameinfo.gi','-d','--gltf_export_format','gltf','--gltf_export_materials','--gltf_textures_adapt','--gltf_export_animations','--gltf_compose_additive','-o','assets/compiled_review/'+out]
 if anims:args+=['--gltf_animation_list',anims]
 with (root/f'reports/v34_export_{tag}.log').open('w') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
 assert r.returncode==0 and (root/'assets/compiled_review'/out).exists(),tag
 return tag
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p:print(list(p.map(export,jobs)))
