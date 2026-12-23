"""The experiment changes rear shirt skinning only; exact56 cape physics."""
import json,shutil,numpy as np
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers53 import replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string,token
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());base=ROOT/p['base'];game=Path(p['game']);name=p['hero_model']+'_c';old=(base/name).read_bytes();new=(game/name).read_bytes();olddata=read(base/name,'DATA');newdata=read(game/name,'DATA')
sa=olddata['m_modelSkeleton'];sb=newdata['m_modelSkeleton'];an=sa['m_boneName'];bn=sb['m_boneName'];helpers=json.loads((ROOT/'config/v57_rear_shirt.json').read_text()).get('belt_surface_helpers',[]);assert set(bn)-set(an)==set(helpers);assert an[:357]==bn[:357]
for i,n in enumerate(an):
 j=bn.index(n)
 for k in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):assert np.allclose(sa[k][i],sb[k][j],atol=1e-4,rtol=0),(n,k)
 pa,pb=sa['m_nParent'][i],sb['m_nParent'][j];assert (an[pa] if pa>=0 else None)==(bn[pb] if pb>=0 else None),n
ob=dict(blocks(old)[1]);nb=dict(blocks(new)[1]);ot=metadata_string(ob[b'DATA']);om=parse_kv3(ot);nm=parse_kv3(metadata_string(nb[b'DATA']));hashes={token(n) for n in helpers};added=[c for c in nm['BoneConstraintList'] if any(s['m_nBoneHash'] in hashes for s in c.get('m_slaves',[]))];assert len(added)==len(helpers);om['BoneConstraintList'].extend(added);mt=ot.splitlines()[0]+'\n'+serialize(om)+'\n';new=replace_data(new,replace_metadata_string(nb[b'DATA'],mt));new=replace_block(new,b'PHYS',ob[b'PHYS']);(game/name).write_bytes(new);assert dict(blocks(new)[1])[b'PHYS']==ob[b'PHYS'];assert parse_kv3(metadata_string(dict(blocks(new)[1])[b'DATA']))==om
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);changed=[]
for f in game.rglob('*'):
 if f.is_file():
  rel=f.relative_to(game)
  if f.read_bytes()!=(base/rel).read_bytes():changed.append(rel.as_posix());shutil.copy2(f,payload/rel)
assert name in changed and set(changed)<={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'},changed
(ROOT/'reports/v57_model.json').write_text(json.dumps(read(game/name,'DATA'),indent=2));(ROOT/'reports/v57_physics.json').write_text(json.dumps(read(game/name,'PHYS'),indent=2));(ROOT/'reports/v57_staging.json').write_text(json.dumps({'passed':True,'changed_resources':changed,'all_physics_bytes_exact56':True,'existing_metadata_exact56':True,'added_belt_surface_constraints':len(added),'animation_prefix357_exact56':True,'existing_parents_binds_retained':True},indent=2));pack(payload,ROOT/'reports/v57_review.vpk');review=ROOT/'staging/v57_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v56_review_game/gameinfo.gi').read_text().replace('v56_compiled','v57_compiled'));print('STAGED57',changed)
