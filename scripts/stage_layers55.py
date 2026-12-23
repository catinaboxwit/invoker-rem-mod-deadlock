"""Retain54 metadata and sleeve tuning; discard the failed reciprocal guards."""
import json,shutil
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers53 import patch,replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v55_plan.json').read_text());base=ROOT/p['base'];game=Path(p['game']);name=p['hero_model']+'_c';old=(base/name).read_bytes();new=(game/name).read_bytes();before=read(base/name,'PHYS');physics=read(game/name,'PHYS');fe=physics['m_pFeModel'];targets={}
for i,n in enumerate(fe['m_CtrlName']):
 if n.startswith('iv_cloth_sleeve_') and i>=fe['m_nStaticNodes'] and n.endswith(('_1','_2')):targets[('m_pFeModel','m_NodeIntegrator',i,'flPointDamping')]=7.
 if n.startswith('iv_cape_surface49_') and i>=fe['m_nStaticNodes']:targets[('m_pFeModel','m_NodeIntegrator',i,'flPointDamping')]=8.
nb=dict(blocks(new)[1]);ob=dict(blocks(old)[1]);new=replace_block(new,b'PHYS',patch(nb[b'PHYS'],targets));nb=dict(blocks(new)[1]);new=replace_data(new,replace_metadata_string(nb[b'DATA'],metadata_string(ob[b'DATA'])));(game/name).write_bytes(new);after=read(game/name,'PHYS');data=read(game/name,'DATA');olddata=read(base/name,'DATA')
for key in olddata['m_modelSkeleton']:
 if key not in ('m_nFlag','m_boneSphere'):assert olddata['m_modelSkeleton'][key]==data['m_modelSkeleton'][key],key
assert metadata_string(dict(blocks(new)[1])[b'DATA'])==metadata_string(ob[b'DATA'])
af=after['m_pFeModel'];oldfe=before['m_pFeModel'];assert not any(mask&16 for mask in af['m_TreeCollisionMasks']);assert not any(r['nCollisionMask']&16 for r in af['m_SphereRigids']);assert all(i<af['m_nStaticNodes'] and af['m_NodeInvMasses'][i]==0 for i,n in enumerate(af['m_CtrlName']) if 'bow_rear' in n)
assert all('bow_rear' in n for n in set(oldfe['m_CtrlName'])-set(af['m_CtrlName']))
for i,n in enumerate(af['m_CtrlName']):
 if 'bow_rear' not in n and not n.startswith('iv_cape_surface49_'):assert af['m_NodeIntegrator'][i]==oldfe['m_NodeIntegrator'][oldfe['m_CtrlName'].index(n)],n
assert {k:v for k,v in after.items() if k!='m_pFeModel'}=={k:v for k,v in before.items() if k!='m_pFeModel'}
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);changed=[]
for f in game.rglob('*'):
 if f.is_file():
  rel=f.relative_to(game)
  if f.read_bytes()!=(base/rel).read_bytes():changed.append(rel.as_posix());shutil.copy2(f,payload/rel)
assert name in changed and set(changed)<={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'},changed
(ROOT/'reports/v55_model.json').write_text(json.dumps(data,indent=2));(ROOT/'reports/v55_physics.json').write_text(json.dumps(after,indent=2));(ROOT/'reports/v55_staging.json').write_text(json.dumps({'passed':True,'changed_resources':changed,'original_metadata_exact54':True,'skeleton_order_parents_binds_exact54':True,'non_cape_non_bow_integrators_exact54_by_name':True,'old_rear_bow_controls_removed':True},indent=2));pack(payload,ROOT/'reports/v55_review.vpk');review=ROOT/'staging/v55_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v53_review_game/gameinfo.gi').read_text().replace('v53_compiled','v55_compiled'));print('STAGED55',changed)
