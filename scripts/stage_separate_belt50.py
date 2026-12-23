"""Retain Build49's exact physics and metadata around the independent belt."""
import copy,json,shutil
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers48 import replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v50_plan.json').read_text());name=p['hero_model']+'_c';base=ROOT/p['base'];game=Path(p['game']);old=(base/name).read_bytes();new=(game/name).read_bytes();a=read(base/name,'PHYS');b=read(game/name,'PHYS');expected=copy.deepcopy(b)
for i,n in enumerate(b['m_pFeModel']['m_CtrlName']):
    if n.startswith('iv_cloth_sleeve_') and i>=b['m_pFeModel']['m_nStaticNodes'] and n.endswith(('_1','_2')):expected['m_pFeModel']['m_NodeIntegrator'][i]['flPointDamping']=7.
    if n.startswith('iv_cape_surface49_') and i>=b['m_pFeModel']['m_nStaticNodes']:expected['m_pFeModel']['m_NodeIntegrator'][i]['flPointDamping']=8.
assert a==expected
oa=dict(blocks(old)[1]);nb=dict(blocks(new)[1]);new=replace_data(new,replace_metadata_string(nb[b'DATA'],metadata_string(oa[b'DATA'])));new=replace_block(new,b'PHYS',oa[b'PHYS']);(game/name).write_bytes(new)
before=read(base/name,'DATA');after=read(game/name,'DATA');sa=before['m_modelSkeleton'];sb=after['m_modelSkeleton'];assert sa['m_boneName']==sb['m_boneName']
for key in sa:
    if key not in ('m_boneSphere','m_nFlag'):assert sa[key]==sb[key],key
assert before['m_modelInfo']==after['m_modelInfo'];assert dict(blocks(new)[1])[b'PHYS']==oa[b'PHYS']
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);changed=[]
for f in game.rglob('*'):
    if not f.is_file():continue
    rel=f.relative_to(game)
    if not (base/rel).exists() or f.read_bytes()!=(base/rel).read_bytes():changed.append(rel.as_posix());(payload/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,payload/rel)
assert set(changed)=={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'},changed
(ROOT/'reports/v50_model.json').write_text(json.dumps(after,indent=2));(ROOT/'reports/v50_physics.json').write_text(json.dumps(a,indent=2));(ROOT/'reports/v50_staging.json').write_text(json.dumps({'changed_resources':changed,'physics_bytes_exact_build49':True,'metadata_exact_build49':True,'original_shirt_source_build46_restored':True,'fresh_body_morph_texture_included':True},indent=2));pack(payload,ROOT/'reports/v50_review.vpk');review=ROOT/'staging/v50_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v49_review_game/gameinfo.gi').read_text().replace('v49_compiled','v50_compiled'));print('STAGED belt hero and updated morph texture; exact Build49 PHYS/metadata')
