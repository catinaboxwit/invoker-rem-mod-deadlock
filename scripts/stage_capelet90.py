"""Stage new capelet attachment rendering while retaining the entire accepted89 PHYS."""
import hashlib,json,shutil,struct
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers53 import replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string
from audit_installed_animation import entries
from package_dmm import pack

p=json.loads((ROOT/'config/runtime_v90_plan.json').read_text());game,base,payload=Path(p['game']),ROOT/p['base'],ROOT/p['payload'];name=p['hero_model']+'_c'
old,compiled=(base/name).read_bytes(),(game/name).read_bytes();before=read(base/name,'PHYS');generated=read(game/name,'PHYS');a,b=before['m_pFeModel'],generated['m_pFeModel']
assert a['m_CtrlName']==b['m_CtrlName'] and len(a['m_BoxRigids'])==len(b['m_BoxRigids'])==126
blob=replace_block(compiled,b'PHYS',dict(blocks(old)[1])[b'PHYS'])
blob=replace_data(blob,replace_metadata_string(dict(blocks(blob)[1])[b'DATA'],metadata_string(dict(blocks(old)[1])[b'DATA'])))
(game/name).write_bytes(blob);data=read(game/name,'DATA');olddata=read(base/name,'DATA')
assert read(game/name,'PHYS')==before
assert dict(blocks(blob)[1])[b'PHYS']==dict(blocks(old)[1])[b'PHYS']
s,t=data['m_modelSkeleton'],olddata['m_modelSkeleton'];assert s['m_boneName']==t['m_boneName'] and s['m_nParent']==t['m_nParent']
for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
    x,y=np.array(s[key]),np.array(t[key])
    if key=='m_boneRotParent':x=np.where((x*y).sum(1)[:,None]<0,-x,x)
    assert np.allclose(x,y,atol=5e-5,rtol=0),key
shutil.copytree(base,payload,dirs_exist_ok=True)
def runtime_parts(raw):
    _,header,_,offset,count=struct.unpack_from('<IHHII',raw);assert header==12;out={};end=0
    for i in range(count):
        at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',raw,at);begin=at+4+rel;out[tag]=raw[begin:begin+size];end=max(end,begin+size)
    return {k:v for k,v in out.items() if k not in (b'REDI',b'RED2')},raw[end:]
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
changed=[];provenance=[];stock_defaults=[]
for file in game.rglob('*_c'):
    if not file.is_file():continue
    rel=file.relative_to(game).as_posix()
    if not (base/rel).exists():
        assert rel.startswith('materials/default/') and rel in stock,rel
        stock_defaults.append(rel);continue
    if file.read_bytes()==(base/rel).read_bytes():continue
    if rel!=name and 'personacape60/' in rel:
        assert runtime_parts(file.read_bytes())==runtime_parts((base/rel).read_bytes()),rel
        provenance.append(rel);continue
    assert rel in (name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'),rel
    changed.append(rel);shutil.copy2(file,payload/rel)
assert name in changed
for label,value in (('model',data),('physics',before)):(ROOT/f'reports/v90_{label}.json').write_text(json.dumps(value,indent=2))
review=ROOT/'staging/v90_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v83_review_game/gameinfo.gi').read_text().replace('v83_compiled','v90_compiled'))
pack(payload,ROOT/'reports/v90_review.vpk')
report={'passed':True,'base_build':89,'changed_resources':sorted(changed),'added_resources':[],'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed},'entire_physics_block_byte_exact89':True,'all_cloth_guards_masks_masses_attraction_and_damping_byte_exact89':True,'all_bones_names_parents_and_binds_preserved':True,'metadata89_preserved_exactly':True,'new_physics_nodes_rods_guards_and_runtime_deformers':0,'compiler_emitted_stock_defaults_not_staged':stock_defaults,'dependency_provenance_only_not_staged':provenance,'native_cloth_executed':False,'native_lower_back_fit_confirmed':False}
(ROOT/'reports/v90_staging.json').write_text(json.dumps(report,indent=2));print('STAGED90',changed,'; entire PHYS byte exact89')
