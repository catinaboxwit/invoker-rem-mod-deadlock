"""Preserve accepted non-cape metadata/physics and stage an isolated review payload."""
import copy,hashlib,json,re,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers53 import patch,replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
from audit_installed_animation import entries

p=json.loads((ROOT/'config/runtime_v60_plan.json').read_text());game=Path(p['game']);base=ROOT/p['base'];name=p['hero_model']+'_c';path=game/name
blob=path.read_bytes();old=(base/name).read_bytes();data=read(path,'DATA');physics=read(path,'PHYS');before=read(base/name,'PHYS');fe=physics['m_pFeModel'];bf=before['m_pFeModel'];targets={}
cape=lambda n:n.startswith(('$cloth_m','iv_cloth_cape_','$cciv_cloth_cape_','iv_cloth_dota_cape_','$cciv_cloth_dota_cape_','iv_cloth_dota_bow_','$cciv_cloth_dota_bow_','iv_cloth_dota_tie_','$cciv_cloth_dota_tie_'))
bn={n:i for i,n in enumerate(bf['m_CtrlName'])};restored=[]
for i,n in enumerate(fe['m_CtrlName']):
 if n not in bn or cape(n):continue
 j=bn[n];restored.append(n)
 for key,value in bf['m_NodeIntegrator'][j].items():
  if fe['m_NodeIntegrator'][i][key]!=value:targets[('m_pFeModel','m_NodeIntegrator',i,key)]=value
 if fe['m_NodeInvMasses'][i]!=bf['m_NodeInvMasses'][j]:targets[('m_pFeModel','m_NodeInvMasses',i)]=bf['m_NodeInvMasses'][j]
# Compare proxy paint back to the authoritative source by the recovered point slot.
source=json.loads((ROOT/'reports/cape_transfer/dota_persona_PHYS.json').read_text())['m_pFeModel'];sn={n:i for i,n in enumerate(source['m_CtrlName'])};proxy_checks=[]
for i,n in enumerate(fe['m_CtrlName']):
 m=re.fullmatch(r'\$cloth_m(\d+)p(\d+)',n)
 if not m:continue
 group,slot=map(int,m.groups());original_group=(0,4,5,8)[group];j=sn[f'$cloth_m{original_group}p{slot}']
 assert (i<fe['m_nStaticNodes'])==(j<source['m_nStaticNodes']),(n,'pinned state')
 expected=copy.deepcopy(source['m_NodeIntegrator'][j]);expected['flGravity']*=.44
 # The decoder recovers paint; preserve exact source coefficients after compiler quantization.
 for key,value in expected.items():
  if abs(fe['m_NodeIntegrator'][i][key]-value)>1e-5:targets[('m_pFeModel','m_NodeIntegrator',i,key)]=value
 proxy_checks.append({'new':n,'source':source['m_CtrlName'][j],'source_index':j,'compiled_index':i,'expected_integrator':expected})
assert len(proxy_checks)==89
if targets:blob=replace_block(blob,b'PHYS',patch(dict(blocks(blob)[1])[b'PHYS'],targets))
blob=replace_data(blob,replace_metadata_string(dict(blocks(blob)[1])[b'DATA'],metadata_string(dict(blocks(old)[1])[b'DATA'])))
path.write_bytes(blob);data=read(path,'DATA');physics=read(path,'PHYS');af=physics['m_pFeModel']
for n in restored:
 i=af['m_CtrlName'].index(n);j=bn[n];assert af['m_NodeIntegrator'][i]==bf['m_NodeIntegrator'][j],n
 assert af['m_NodeInvMasses'][i]==bf['m_NodeInvMasses'][j],n
assert {k:v for k,v in physics.items() if k!='m_pFeModel'}=={k:v for k,v in before.items() if k!='m_pFeModel'}
assert len(af['m_FitMatrices'])==2 and len(af['m_CtrlSoftOffsets'])>=108
s=data['m_modelSkeleton'];old_s=read(base/name,'DATA')['m_modelSkeleton'];oldnames=old_s['m_boneName'];newnames=s['m_boneName']
assert oldnames[:283]==newnames[:283]
assert [n for n in newnames if n in oldnames][:357]==oldnames[:357]
assert set(oldnames)<=set(newnames) and len(set(newnames)-set(oldnames))==10
changed_bind=[]
for i,n in enumerate(oldnames):
 j=newnames.index(n)
 for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
  if not np.allclose(old_s[key][i],s[key][j],atol=1e-4,rtol=0):changed_bind.append(n);break
allowed={v['target_name'] for v in json.loads((ROOT/'reports/cape_transfer/transfer_blueprint.json').read_text())['bone_mapping'].values()}
unexpected=[n for n in changed_bind if n not in allowed and not n.startswith('iv_cloth_cape_')]
assert not unexpected,unexpected
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);changed=[];added=[];skipped_stock=[]
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
for file in game.rglob('*'):
 if not file.is_file() or not file.name.endswith('_c'):continue
 rel=file.relative_to(game);original=base/rel
 if original.exists() and file.read_bytes()==original.read_bytes():continue
 if not original.exists() and 'personacape60' not in rel.as_posix():
  assert rel.as_posix().startswith('materials/default/') and rel.as_posix() in stock,rel
  skipped_stock.append(rel.as_posix());stale=payload/rel
  if stale.exists():
   assert stale.resolve().is_relative_to(payload.resolve());stale.unlink()
  continue
 if original.exists():changed.append(rel.as_posix())
 else:added.append(rel.as_posix())
 dest=payload/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,dest)
assert set(changed)<={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'}
assert all('personacape60' in n for n in added)
for label,value in [('model',data),('physics',physics)]:
 (ROOT/f'reports/v60_{label}.json').write_text(json.dumps(value,indent=2))
review=ROOT/'staging/v60_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v59_review_game/gameinfo.gi').read_text().replace('v59_compiled','v60_compiled'))
pack(payload,ROOT/'reports/v60_review.vpk')
report={'passed':True,'base_build':59,'changed_resources':changed,'added_resources':added,'metadata_exact59':True,
 'hard_physics_exact59':True,'non_cape_physical_controls_preserved':restored,'restored_scalar_leaves':len(targets),
 'original_proxy_integrator_mapping':proxy_checks,'existing_non_cape_binds_preserved':True,'changed_existing_bind_bones':sorted(set(changed_bind)),
 'compiler_emitted_stock_defaults_not_overridden':skipped_stock,
 'stock_model_prefix283_preserved':True,'prior_prefix357_relative_order_preserved':True,'full_prefix357_preserved':False,
 'new_bones':sorted(set(newnames)-set(oldnames)),
 'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed+added},'native_cloth_executed':False}
(ROOT/'reports/v60_staging.json').write_text(json.dumps(report,indent=2));print('STAGED60 changed',changed,'added',added,'non-cape controls',len(restored),'scalar corrections',len(targets))
