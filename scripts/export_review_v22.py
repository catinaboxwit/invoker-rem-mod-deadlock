import subprocess,concurrent.futures
from pathlib import Path
root=Path.cwd();cli=root/'tools/cli/Source2Viewer-CLI.exe';jobs=[('hero','models/heroes_wip/familiar/familiar_wip.vmdl_c','v22_sleeves_straps.gltf','weapon_stand_idle,shoot_idle'),('loose','models/heroes_wip/familiar/familiar_pillow.vmdl_c','v22_loose_book.gltf',None)]+[(n,f'models/invoker_rem/hand22/orb_{n}.vmdl_c',f'v22_orb_{n}.gltf',None) for n in ['quas','wex','exort']]
def export(job):
 tag,path,out,anims=job;args=[str(cli),'-i','reports/v22_review.vpk','--vpk_filepath',path,'--game','staging/v22_review_game/gameinfo.gi','-d','--gltf_export_format','gltf','--gltf_export_materials','--gltf_textures_adapt','--gltf_export_animations','--gltf_compose_additive','-o','assets/compiled_review/'+out]
 if anims:args+=['--gltf_animation_list',anims]
 with (root/f'reports/v22_export_{tag}.log').open('w') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
 assert r.returncode==0 and (root/'assets/compiled_review'/out).exists(),tag
 return tag
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p:print(list(p.map(export,jobs)))
