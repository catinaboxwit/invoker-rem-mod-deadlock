import json,subprocess
from pathlib import Path
root=Path.cwd();args=['tools/cli/Source2Viewer-CLI.exe','-i','reports/v26_review.vpk','--vpk_filepath','models/heroes_wip/familiar/familiar_wip.vmdl_c','--game','staging/v26_review_game/gameinfo.gi','-d','--gltf_export_format','gltf','--gltf_export_materials','--gltf_textures_adapt','--gltf_export_animations','--gltf_compose_additive','--gltf_animation_list','weapon_stand_idle,weapon_to_occ_idle,out_of_combat_stand_idle,weapon_run_n,shoot_idle','-o','assets/compiled_review/v26_open_book.gltf']
with Path('reports/v26_export.log').open('w') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
assert r.returncode==0
print('EXPORTED')
