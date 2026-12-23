import json,shutil,numpy as np
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers53 import patch,replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v59_plan.json').read_text());base=ROOT/p['base'];game=Path(p['game']);name=p['hero_model']+'_c';old=(base/name).read_bytes();new=(game/name).read_bytes();data=read(game/name,'DATA');phys=read(game/name,'PHYS');before=read(base/name,'PHYS');fe=phys['m_pFeModel'];bf=before['m_pFeModel'];targets={}
assert fe['m_CtrlName']==bf['m_CtrlName']
for i,n in enumerate(fe['m_CtrlName']):
 for key,value in bf['m_NodeIntegrator'][i].items():
  if isinstance(value,float) and fe['m_NodeIntegrator'][i].get(key)!=value:targets[('m_pFeModel','m_NodeIntegrator',i,key)]=value
for i,value in enumerate(bf['m_NodeInvMasses']):
 if fe['m_NodeInvMasses'][i]!=value:targets[('m_pFeModel','m_NodeInvMasses',i)]=value
nb=dict(blocks(new)[1]);ob=dict(blocks(old)[1]);new=replace_block(new,b'PHYS',patch(nb[b'PHYS'],targets));nb=dict(blocks(new)[1]);new=replace_data(new,replace_metadata_string(nb[b'DATA'],metadata_string(ob[b'DATA'])));(game/name).write_bytes(new);payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);changed=[]
for f in game.rglob('*'):
 if f.is_file():
  rel=f.relative_to(game)
  if f.read_bytes()!=(base/rel).read_bytes():changed.append(rel.as_posix());shutil.copy2(f,payload/rel)
assert set(changed)<={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'}
(ROOT/'reports/v59_model.json').write_text(json.dumps(read(game/name,'DATA'),indent=2));(ROOT/'reports/v59_physics.json').write_text(json.dumps(read(game/name,'PHYS'),indent=2));(ROOT/'reports/v59_staging.json').write_text(json.dumps({'changed_resources':changed,'metadata_exact58':True,'restored_integrator_scalars':len(targets)},indent=2));pack(payload,ROOT/'reports/v59_review.vpk');review=ROOT/'staging/v59_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v57_review_game/gameinfo.gi').read_text().replace('v57_compiled','v59_compiled'));print('STAGED58',changed)

