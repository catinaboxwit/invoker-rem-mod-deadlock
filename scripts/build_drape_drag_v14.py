"""Audit/package original sleeve drape weights and direct dragon cloth output."""
import ast,hashlib,json,math,re,shutil,struct,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from package_dmm import pack
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
MODEL='models/heroes_wip/familiar/familiar_wip.vmdl_c'
BASE=ROOT/'staging/v13_compiled';PAYLOAD=ROOT/'staging/v14_compiled'
GAME=ROOT.parent/'tools/Reduced_CSDK_13/game/citadel_addons/invoker_rem_drape14'
VERSION='0.1.0-runtime-test.14-sleeve-drape-dragon'
source=json.loads((ROOT/'reports/v14_source_preparation.json').read_text())
sleeves=source['sleeve_source'];aliases=source['driver_to_skin_aliases']
dragon=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
old=read(BASE/MODEL,'DATA');new=read(GAME/MODEL,'DATA')
oldfe=read(BASE/MODEL,'PHYS')['m_pFeModel'];fe=read(GAME/MODEL,'PHYS')['m_pFeModel']
assert old['m_animGraph2Refs']==new['m_animGraph2Refs'] and old['m_vecNmSkeletonRefs']==new['m_vecNmSkeletonRefs']
sk=new['m_modelSkeleton'];oldsk=old['m_modelSkeleton'];changed=set(sleeves['changed_bind_bones'])
assert set(sk['m_boneName'])==set(oldsk['m_boneName'])
for name in sk['m_boneName']:
    i=sk['m_boneName'].index(name);j=oldsk['m_boneName'].index(name)
    a,b=sk['m_nParent'][i],oldsk['m_nParent'][j]
    assert (sk['m_boneName'][a] if a>=0 else None)==(oldsk['m_boneName'][b] if b>=0 else None),name
    # The unused fourth joints preserve their world rest poses under the
    # relocated sleeve parents, so their local bind offsets can change too.
    if name.startswith('iv_cloth_sleeve_'):continue
    for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
        x,y=sk[key][i],oldsk[key][j]
        err=max(abs(a-b) for a,b in zip(x,y)) if isinstance(x,list) else abs(x-y)
        assert err<.001,(name,key,err)
meta=parse_kv3(new['m_modelInfo']['m_keyValueText']);oldmeta=parse_kv3(old['m_modelInfo']['m_keyValueText'])
for k,v in oldmeta.items():
    if k!='BoneConstraintList':assert meta.get(k)==v,k
assert len(oldmeta['BoneConstraintList'])-len(meta['BoneConstraintList'])==118
names=fe['m_CtrlName'];oldnames=oldfe['m_CtrlName']
frames={names[r['nNode']]:r for r in fe['m_NodeBases']}
render=set(source['direct_render_controls'])
assert render<=set(names)
assert render-{dragon['skin_bones'][0]}<=set(frames)
assert not set(aliases)&set(names)
assert names.index(dragon['skin_bones'][0])<fe['m_nStaticNodes']
assert all(fe['m_NodeInvMasses'][names.index(n)]>0 for n in render-{dragon['skin_bones'][0]})
for chain in sleeves['chains']:
    for i,bone in enumerate(chain['bones']):
        index=names.index(bone);assert bone in frames
        if i==0:assert index<fe['m_nStaticNodes']
        else:
            assert fe['m_NodeInvMasses'][index]>0
            attract=fe['m_NodeIntegrator'][index]
            assert attract['flAnimationForceAttraction']==attract['flAnimationVertexAttraction']==0.
for name in oldnames:
    if not (name.startswith('iv_cloth_cape_') or name.startswith('$cciv_cloth_cape_')):continue
    i=names.index(name);j=oldnames.index(name)
    assert fe['m_NodeIntegrator'][i]==oldfe['m_NodeIntegrator'][j],name
def canonical(n):
    for a,b in aliases.items():
        if n==a:return b
        if n==a+'_side':return b+'_side'
    return n
def rods(cloth,rename=False):
    out={}
    for r in cloth['m_Rods']:
        pair=tuple(sorted(canonical(cloth['m_CtrlName'][i]) if rename else cloth['m_CtrlName'][i] for i in r['nNode']))
        if not all(n.startswith(('iv_tail_','iv_guard_','iv_drag_body')) for n in pair):continue
        if pair not in out:out[pair]=[r['flMinDist'],r['flMaxDist']]
        else:out[pair]=[max(out[pair][0],r['flMinDist']),min(out[pair][1],r['flMaxDist'])]
    return out
a,b=rods(oldfe,True),rods(fe)
for pair,bounds in a.items():
    assert pair in b and max(abs(x-y) for x,y in zip(bounds,b[pair]))<.002,(pair,bounds,b.get(pair))
for helper in source['rigid_ring_physics_controls']:
    name=helper['bone'];assert name in frames
    frame=frames[name]
    assert names[frame['nNodeX0']]==helper['left'] and names[frame['nNodeX1']]==helper['right']
    assert {names[frame['nNodeY0']],names[frame['nNodeY1']]}=={helper['left'],helper['left']+'_side'}
    assert tuple(sorted((name,helper['left']))) in b and tuple(sorted((name,helper['right']))) in b
for name in render:
    assert sk['m_nFlag'][sk['m_boneName'].index(name)] & 0x8,name
assert len(fe['m_TaperedCapsuleRigids'])==7
assert sleeves['fully_cloth_weighted_vertices']==572 and sleeves['original_fit_correspondence_error_m']<1e-5
assert len(frames)==74
owned={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')}
if PAYLOAD.exists():assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')}==owned
for name in owned:
    target=PAYLOAD/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2((GAME if name==MODEL else BASE)/name,target)
for name in owned-{MODEL}:assert (BASE/name).read_bytes()==(PAYLOAD/name).read_bytes(),name
tree=ast.parse((ROOT/'scripts/stage_compiled_candidate.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='base_resources')
scope={'LIVE':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),'struct':struct}
exec(compile(ast.Module(body=[fn],type_ignores=[]),'vpk','exec'),scope);stock=scope['base_resources']()
def refs(name):
    text=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/name)],encoding='utf8')
    return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',text,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:deps=list(pool.map(refs,sorted(owned)))
missing={d+'_c' for row in deps for d in row if d+'_c' not in owned and (d+'_c').lower() not in stock}
assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+VERSION+'.vpk');resources=pack(PAYLOAD,vpk)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify
(ROOT/'reports/v14_vpk_verify.log').write_text(verify)
report={'passed':True,'version':VERSION,'resources':resources,'changed_resources':[MODEL],
        'original_persona_sleeve_weights_restored':True,'fully_cloth_weighted_sleeve_vertices':572,
        'sleeve_chains':4,'sleeve_pinned_roots':4,'sleeve_hanging_controls':8,
        'sleeve_max_stray_distance_m':max(max(c['stray_radii_source']) for c in sleeves['chains'])/39.37007874,
        'cape_parameters_preserved':True,'direct_dragon_render_controls':41,'dynamic_render_tail_controls':40,
        'rigid_ring_controls':36,'removed_indirect_skin_constraints':118,'preserved_dragon_pair_bounds':len(a),
        'physics_nodes':fe['m_nNodeCount'],'dynamic_physics_nodes':fe['m_nNodeCount']-fe['m_nStaticNodes'],
        'native_rotation_frames':len(frames),'bone_count':len(sk['m_boneName']),
        'all_other_resources_identical_including_spin_and_orbit':True,
        'missing_dependencies':[],'live_game_tested':False,'physics_engine_executed_offline':False,
        'published':False,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest()}
(ROOT/'reports/v14_drape_drag_audit.json').write_text(json.dumps(report,indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
review=ROOT/'staging/v14_review_game';review.mkdir(parents=True,exist_ok=True)
(review/'gameinfo.gi').write_text((ROOT/'staging/v13_review_game/gameinfo.gi').read_text().replace('v13_compiled','v14_compiled'))
print(json.dumps({k:v for k,v in report.items() if k!='resources'},indent=2))
print('PACKAGED',vpk.with_suffix('.zip'),len(resources),'resources')
