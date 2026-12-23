"""Stage91 assets; patch only front-tie spatial data into exact90 physics."""
import json,copy,hashlib,shutil,re,struct
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from outfit91_common import loadplan
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers53 import decode_numbers,patch,replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
from audit_installed_animation import entries

p=loadplan(91);base,payload,game=ROOT/p['base'],ROOT/p['payload'],Path(p['game']);name=p['hero_model']+'_c';old=(base/name).read_bytes();compiled=(game/name).read_bytes();rawold=dict(blocks(old)[1])[b'PHYS'];rawnew=dict(blocks(compiled)[1])[b'PHYS'];before=decode_numbers(rawold);generated=decode_numbers(rawnew);fe=before['m_pFeModel'];nf=generated['m_pFeModel'];wanted=copy.deepcopy(before);wf=wanted['m_pFeModel'];targets={};names=fe['m_CtrlName'];assert names==nf['m_CtrlName'] and len(names)==149
def isfront(i):return names[i].startswith('$cloth_m3p') or names[i] in ('iv_cloth_dota_tie_0','iv_cloth_dota_tie_1')
frontids=[i for i in range(len(names)) if isfront(i)];assert len(frontids)==17
def setv(path,value):
    obj=wanted
    for k in path[:-1]:obj=obj[k]
    value=float(np.float32(value)) if isinstance(value,(float,np.floating)) else value
    if obj[path[-1]]!=value:obj[path[-1]]=value;targets[path]=value
def put(path,v):setv(('m_pFeModel',)+path,v)
for i in frontids:
    for k in range(3):put(('m_InitPose',i,k),nf['m_InitPose'][i][k])
    assert abs(float(np.dot(fe['m_InitPose'][i][4:],nf['m_InitPose'][i][4:])))>.99999
for key in ('m_CtrlOffsets','m_CtrlSoftOffsets','m_LockToParent'):
    lookup={(r['nCtrlParent'],r['nCtrlChild']):r for r in nf[key]}
    for i,r in enumerate(fe[key]):
        if not isfront(r['nCtrlChild']):continue
        other=lookup[(r['nCtrlParent'],r['nCtrlChild'])]
        for k,v in enumerate(other['vOffset']):put((key,i,'vOffset',k),v)
for i,r in enumerate(fe['m_ReverseOffsets']):
    if isfront(r['nBoneCtrl']) or isfront(r['nTargetNode']):
        other=next(v for v in nf['m_ReverseOffsets'] if v['nBoneCtrl']==r['nBoneCtrl'] and v['nTargetNode']==r['nTargetNode'])
        for k,v in enumerate(other['vOffset']):put(('m_ReverseOffsets',i,'vOffset',k),v)
for i,r in enumerate(fe['m_Rods']):
    a,b=r['nNode']
    if isfront(a) or isfront(b):
        assert isfront(a) and isfront(b)
        for key in ('flMinDist','flMaxDist'):put(('m_Rods',i,key),r[key]*1.4)
for i,r in enumerate(fe['m_SimdRods']):
    for lane,(a,b) in enumerate(zip(*r['nNode'])):
        if isfront(a) or isfront(b):
            assert isfront(a) and isfront(b)
            for key in ('f4MinDist','f4MaxDist'):put(('m_SimdRods',i,key,lane),r[key][lane]*1.4)
static=fe['m_nStaticNodes']
for i in frontids:
    if i>=static:put(('m_NodeCollisionRadii',i-static),nf['m_NodeCollisionRadii'][i-static])
for i,r in enumerate(fe['m_FitMatrices']):
    if not isfront(r['nNode']):continue
    other=next(v for v in nf['m_FitMatrices'] if v['nNode']==r['nNode']);assert r['nEnd']==other['nEnd'] and r['nBeginDynamic']==other['nBeginDynamic']
    for key,limit in (('bone',3),('vCenter',3)):
        for k in range(limit):put(('m_FitMatrices',i,key,k),other[key][k])
for i,r in enumerate(fe['m_FitWeights']):
    if isfront(r['nNode']):
        assert nf['m_FitWeights'][i]['nNode']==r['nNode'];put(('m_FitWeights',i,'flWeight'),nf['m_FitWeights'][i]['flWeight'])
for i,r in enumerate(fe['m_AnimStrayRadii']):
    if any(isfront(n) for n in r['nNode']):put(('m_AnimStrayRadii',i,'flMaxDist'),r['flMaxDist']*1.4)
for i,r in enumerate(fe['m_SimdAnimStrayRadii']):
    for lane,pair in enumerate(zip(*r['nNode'])):
        if any(isfront(n) for n in pair):put(('m_SimdAnimStrayRadii',i,'flMaxDist',lane),r['flMaxDist'][lane]*1.4)
newphys=patch(rawold,targets);assert decode_numbers(newphys)==wanted
for k in fe:
    if k not in {path[1] for path in targets}:assert wf[k]==fe[k],k
assert wf['m_TaperedCapsuleRigids']==fe['m_TaperedCapsuleRigids'] and wf['m_BoxRigids']==fe['m_BoxRigids'] and wf['m_TreeCollisionMasks']==fe['m_TreeCollisionMasks']
assert wf['m_NodeIntegrator']==fe['m_NodeIntegrator'] and wf['m_NodeInvMasses']==fe['m_NodeInvMasses']
for i in range(len(names)):
    if not isfront(i):assert wf['m_InitPose'][i]==fe['m_InitPose'][i],names[i]
blob=replace_block(compiled,b'PHYS',newphys);blob=replace_data(blob,replace_metadata_string(dict(blocks(blob)[1])[b'DATA'],metadata_string(dict(blocks(old)[1])[b'DATA'])));(game/name).write_bytes(blob);data=read(game/name,'DATA');od=read(base/name,'DATA');a,b=data['m_modelSkeleton'],od['m_modelSkeleton'];assert a['m_boneName']==b['m_boneName'] and a['m_nParent']==b['m_nParent']
for k in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
    for i,n in enumerate(a['m_boneName']):
        if n in ('iv_cloth_dota_tie_0','iv_cloth_dota_tie_1'):continue
        x,y=np.array(a[k][i]),np.array(b[k][i]);x=-x if k=='m_boneRotParent' and np.dot(x,y)<0 else x;assert np.allclose(x,y,atol=5e-5,rtol=0),(n,k)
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
        assert ('outfit91' in rel or rel.endswith('.vtex_c') and '/invoker_rem/' in rel),rel
        added.append(rel);dest=payload/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,dest);continue
    if file.read_bytes()==prev.read_bytes():continue
    if rel!=name and parts(file.read_bytes())==parts(prev.read_bytes()):provenance.append(rel);continue
    assert rel==name or rel.endswith('.vtex_c') and '/invoker_rem/' in rel or rel in ('models/invoker_rem/invoker_kid_body.vmat_c','models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'),rel
    changed.append(rel);shutil.copy2(file,payload/rel)
for file in payload.rglob('*_c'):
    rel=file.relative_to(payload).as_posix()
    if not (base/rel).exists() and rel not in added:file.unlink()
assert name in changed
for label,x in (('model',data),('physics',read(game/name,'PHYS'))):(ROOT/f'reports/v91_{label}.json').write_text(json.dumps(x,indent=2))
review=ROOT/'staging/v91_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v90_review_game/gameinfo.gi').read_text().replace('v90_compiled','v91_compiled'));pack(payload,ROOT/'reports/v91_review.vpk')
report={'passed':True,'base_build':90,'changed_resources':sorted(changed),'added_resources':sorted(added),'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed+added},'front_tie_only_spatial_physics_patch':True,'all_non_front_tie_physics_values_preserved_exact90':True,'all_integrators_masses_collision_masks_and_guards_exact90':True,'new_guards_nodes_or_rods':0,'all_non_front_tie_bone_binds_preserved':True,'metadata90_preserved_exactly':True,'dependency_provenance_only_not_staged':provenance,'compiler_stock_defaults_not_staged':defaults,'native_cloth_executed':False};(ROOT/'reports/v91_staging.json').write_text(json.dumps(report,indent=2));(ROOT/'reports/build91/physics_patch.json').write_text(json.dumps({'base_build':90,'front_control_names':[names[i] for i in frontids],'patches':[{'path':list(k),'value':v} for k,v in targets.items()],'new_solver_parameters_or_guards':0},indent=2));print('STAGED91 changed',len(changed),'added',len(added),'; only front-tie spatial fields changed in PHYS')
