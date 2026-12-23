import copy,json,shutil,numpy as np
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers53 import patch,replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string,token
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v56_plan.json').read_text());base=ROOT/p['base'];game=Path(p['game']);name=p['hero_model']+'_c';old=(base/name).read_bytes();new=(game/name).read_bytes();before=read(base/name,'DATA');data=read(game/name,'DATA');physics=read(game/name,'PHYS');fe=physics['m_pFeModel'];targets={}
sa=before['m_modelSkeleton'];sb=data['m_modelSkeleton'];an=sa['m_boneName'];bn=sb['m_boneName'];assert set(an)==set(bn) and an[:357]==bn[:357]
for i,n in enumerate(an):
 j=bn.index(n)
 for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
  if n.startswith(('iv_cape_surface49_','iv_cape_frame49')):assert np.allclose(sa[key][i],sb[key][j],atol=1e-4,rtol=0),(n,key)
  else:assert sa[key][i]==sb[key][j],(n,key)
 pa,pb=sa['m_nParent'][i],sb['m_nParent'][j];assert (an[pa] if pa>=0 else None)==(bn[pb] if pb>=0 else None),n
for i,n in enumerate(fe['m_CtrlName']):
 if n.startswith('iv_cloth_sleeve_') and i>=fe['m_nStaticNodes'] and n.endswith(('_1','_2')):targets[('m_pFeModel','m_NodeIntegrator',i,'flPointDamping')]=7.
assert not any(n.startswith('iv_cape_surface49_') for n in fe['m_CtrlName'])
nb=dict(blocks(new)[1]);ob=dict(blocks(old)[1]);new=replace_block(new,b'PHYS',patch(nb[b'PHYS'],targets));nb=dict(blocks(new)[1]);oldtext=metadata_string(ob[b'DATA']);meta=parse_kv3(oldtext);hashes={token(n) for n in data['m_modelSkeleton']['m_boneName'] if n.startswith(('iv_cape_surface49_','iv_cape_frame49'))};removed=[c for c in meta['BoneConstraintList'] if any(s.get('m_nBoneHash') in hashes for s in c.get('m_slaves',[]))];assert len(removed)==89,len(removed);meta['BoneConstraintList']=[c for c in meta['BoneConstraintList'] if c not in removed];newtext=oldtext.splitlines()[0]+'\n'+serialize(meta)+'\n';new=replace_data(new,replace_metadata_string(nb[b'DATA'],newtext));(game/name).write_bytes(new);data=read(game/name,'DATA');physics=read(game/name,'PHYS');oldphys=read(base/name,'PHYS');af=physics['m_pFeModel'];bf=oldphys['m_pFeModel']
for i,n in enumerate(af['m_CtrlName']):
 if n in bf['m_CtrlName'] and not any(s in n for s in ('iv_cloth_cape_','iv_cloth_dota_cape_collar_')):assert af['m_NodeIntegrator'][i]==bf['m_NodeIntegrator'][bf['m_CtrlName'].index(n)],n
assert {k:v for k,v in physics.items() if k!='m_pFeModel'}=={k:v for k,v in oldphys.items() if k!='m_pFeModel'}
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);changed=[]
for f in game.rglob('*'):
 if f.is_file():
  rel=f.relative_to(game)
  if f.read_bytes()!=(base/rel).read_bytes():changed.append(rel.as_posix());shutil.copy2(f,payload/rel)
assert name in changed and set(changed)<={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'},changed
(ROOT/'reports/v56_model.json').write_text(json.dumps(data,indent=2));(ROOT/'reports/v56_physics.json').write_text(json.dumps(physics,indent=2));(ROOT/'reports/v56_staging.json').write_text(json.dumps({'passed':True,'changed_resources':changed,'removed_later_cape_constraints':len(removed),'animation_bone_prefix357_exact55':True,'all_bone_names_and_parents_retained':True,'active_binds_exact55_unused_cape49_binds_within_3_micrometers':True,'non_cape_integrators_exact55':True,'all_other_metadata_exact55':True},indent=2));pack(payload,ROOT/'reports/v56_review.vpk');review=ROOT/'staging/v56_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v55_review_game/gameinfo.gi').read_text().replace('v55_compiled','v56_compiled'));print('STAGED56',changed)
