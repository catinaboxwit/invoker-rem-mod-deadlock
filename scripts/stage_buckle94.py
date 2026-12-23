"""Stage Build94 while retaining the entire accepted93 physics block."""
import json,hashlib,shutil,struct
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from outfit91_common import loadplan
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers53 import replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
from audit_installed_animation import entries
p=loadplan(94);base,payload,game=ROOT/p['base'],ROOT/p['payload'],Path(p['game']);name=p['hero_model']+'_c';old=(base/name).read_bytes();compiled=(game/name).read_bytes();rawold=dict(blocks(old)[1])[b'PHYS'];blob=replace_block(compiled,b'PHYS',rawold);blob=replace_data(blob,replace_metadata_string(dict(blocks(blob)[1])[b'DATA'],metadata_string(dict(blocks(old)[1])[b'DATA'])));(game/name).write_bytes(blob);data=read(game/name,'DATA');od=read(base/name,'DATA');a,b=data['m_modelSkeleton'],od['m_modelSkeleton'];assert a['m_boneName']==b['m_boneName'] and a['m_nParent']==b['m_nParent']
for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
 for i,n in enumerate(a['m_boneName']):
  x,y=np.array(a[key][i]),np.array(b[key][i]);x=-x if key=='m_boneRotParent' and np.dot(x,y)<0 else x;assert np.allclose(x,y,atol=5e-5,rtol=0),(n,key)
assert dict(blocks(blob)[1])[b'PHYS']==rawold
shutil.copytree(base,payload,dirs_exist_ok=True)
def parts(raw):
    length,header,ver,off,count=struct.unpack_from('<IHHII',raw);out={};end=0
    for i in range(count):
        at=8+off+12*i;tag,rel,size=struct.unpack_from('<4sII',raw,at);start=at+4+rel;out[tag]=raw[start:start+size];end=max(end,start+size)
    return {k:v for k,v in out.items() if k not in (b'REDI',b'RED2')},raw[end:]
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'));changed=[];added=[];provenance=[];defaults=[]
def references(raw):
    out=[]
    _,header,_,offset,count=struct.unpack_from('<IHHII',raw);assert header==12
    for i in range(count):
        at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',raw,at);data=raw[at+4+rel:at+4+rel+size]
        if tag!=b'RERL':continue
        off,count=struct.unpack_from('<II',data)
        for i in range(count):
            pos=off+i*16;_,rel=struct.unpack_from('<QI',data,pos);start=pos+8+rel;out.append(data[start:data.index(0,start)].decode()+'_c')
    return out
needed=set();pending=[name,'models/invoker_rem/invoker_kid_body.vmat_c']
while pending:
    rel=pending.pop()
    if rel in needed:continue
    needed.add(rel);file=game/rel;previous=base/rel
    if not file.exists():continue
    raw=file.read_bytes()
    if previous.exists() and rel!=name and parts(raw)==parts(previous.read_bytes()):raw=previous.read_bytes()
    pending.extend(references(raw))
for file in game.rglob('*_c'):
    if not file.is_file():continue
    rel=file.relative_to(game).as_posix();prev=base/rel
    if not prev.exists():
        if rel.startswith('materials/default/') and rel in stock:defaults.append(rel);continue
        if rel not in needed:continue
        assert ('garments94' in rel or rel.endswith('.vtex_c') and '/invoker_rem/' in rel),rel
        added.append(rel);dest=payload/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,dest);continue
    if file.read_bytes()==prev.read_bytes():continue
    if rel!=name and parts(file.read_bytes())==parts(prev.read_bytes()):provenance.append(rel);continue
    assert rel==name or rel.endswith('.vtex_c') and '/invoker_rem/' in rel or rel in ('models/invoker_rem/outfit91/leather.vmat_c','models/invoker_rem/outfit91/gold.vmat_c','models/invoker_rem/invoker_kid_body.vmat_c','models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'),rel
    changed.append(rel);shutil.copy2(file,payload/rel)
for file in payload.rglob('*_c'):
    rel=file.relative_to(payload).as_posix()
    if not (base/rel).exists() and rel not in added:file.unlink()
assert name in changed
for label,x in (('model',data),('physics',read(game/name,'PHYS'))):(ROOT/f'reports/v94_{label}.json').write_text(json.dumps(x,indent=2))
review=ROOT/'staging/v94_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v93_review_game/gameinfo.gi').read_text().replace('v93_compiled','v94_compiled'));pack(payload,ROOT/'reports/v94_review.vpk')
report={'passed':True,'base_build':93,'changed_resources':sorted(changed),'added_resources':sorted(added),'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed+added},'entire_physics_block_byte_exact93':True,'all_bone_binds_preserved93':True,'metadata93_preserved_exactly':True,'new_guards_nodes_or_rods':0,'native_cloth_executed':False,'dependency_provenance_only_not_staged':provenance};(ROOT/'reports/v94_staging.json').write_text(json.dumps(report,indent=2));print('STAGED94 changed',len(changed),'added',len(added),'PHYS byte-exact93')
