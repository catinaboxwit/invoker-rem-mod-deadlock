"""Package native tail topology, hard render-length locks and stabilized sleeve roots."""
import ast,hashlib,itertools,json,math,re,shutil,struct,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runtime_common import ROOT,parse_kv3,walk
from inspect_secondary_motion import read
from package_dmm import pack
SDK=ROOT.parent/'tools/Reduced_CSDK_13';GAME=SDK/'game/citadel_addons/invoker_rem_native15'
CONTENT=SDK/'content/citadel_addons/invoker_rem_native15'
BASE=ROOT/'staging/v14_compiled';PAYLOAD=ROOT/'staging/v15_compiled'
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe';MODEL='models/heroes_wip/familiar/familiar_wip.vmdl_c'
VERSION='0.1.0-runtime-test.15-native-tail-stability'
tail=json.loads((ROOT/'config/v15_native_tail.json').read_text());order=tail['render_chain'];render=set(order)
plan=json.loads((ROOT/'reports/v15_native_preparation.json').read_text())
old=read(BASE/MODEL,'DATA');new=read(GAME/MODEL,'DATA');fe=read(GAME/MODEL,'PHYS')['m_pFeModel'];oldfe=read(BASE/MODEL,'PHYS')['m_pFeModel']
assert old['m_animGraph2Refs']==new['m_animGraph2Refs'] and old['m_vecNmSkeletonRefs']==new['m_vecNmSkeletonRefs']
meta=parse_kv3(new['m_modelInfo']['m_keyValueText']);oldmeta=parse_kv3(old['m_modelInfo']['m_keyValueText']);assert meta==oldmeta
sk=new['m_modelSkeleton'];oldsk=old['m_modelSkeleton'];assert set(sk['m_boneName'])==set(oldsk['m_boneName'])
for name in sk['m_boneName']:
    i=sk['m_boneName'].index(name);j=oldsk['m_boneName'].index(name);a=sk['m_nParent'][i];b=oldsk['m_nParent'][j]
    parent=sk['m_boneName'][a] if a>=0 else None
    if name in render:assert parent==('hand_L' if name==order[0] else order[order.index(name)-1]),name
    else:
        assert parent==(oldsk['m_boneName'][b] if b>=0 else None),name
        for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
            x,y=sk[key][i],oldsk[key][j]
            err=max(abs(a-b) for a,b in zip(x,y)) if isinstance(x,list) else abs(x-y)
            assert err<.001,(name,key,err)
def qmul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    return [w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z]
def rotate(q,p):return qmul(qmul(q,list(p)+[0]),[-q[0],-q[1],-q[2],q[3]])[:3]
def world(skeleton):
    cache={}
    def one(index):
        if index in cache:return cache[index]
        pos=skeleton['m_bonePosParent'][index];rot=skeleton['m_boneRotParent'][index];parent=skeleton['m_nParent'][index]
        if parent>=0:
            p,q=one(parent);pos=[x+y for x,y in zip(p,rotate(q,pos))];rot=qmul(q,rot)
        cache[index]=(pos,rot);return pos,rot
    return {name:one(i) for i,name in enumerate(skeleton['m_boneName'])}
a,b=world(oldsk),world(sk)
world_position_error=max(math.dist(a[n][0],b[n][0]) for n in render)
world_quat_error=max(1-abs(sum(x*y for x,y in zip(a[n][1],b[n][1]))) for n in render)
assert world_position_error<.003 and world_quat_error<1e-5,(world_position_error,world_quat_error)
names=fe['m_CtrlName'];oldnames=oldfe['m_CtrlName'];frames={names[r['nNode']]:r for r in fe['m_NodeBases']}
assert render<=set(names) and render-{order[0]}<=set(frames)
assert not any(n.startswith(('iv_drag_','iv_guard_')) for n in names)
doc=parse_kv3((CONTENT/MODEL.removesuffix('_c')).read_text())
assert not any(n.get('_class')=='ImportedCloth' for n in walk(doc))
locks={names[r['nCtrlChild']]:r for r in fe['m_LockToParent']}
static={n for i,n in enumerate(names) if i<fe['m_nStaticNodes']}
assert render<=set(locks)|static
assert render&static==set(order[:2]),render&static
stress=[]
for i,name in enumerate(order[1:],1):
    rest=math.dist(b[order[i-1]][0],b[name][0])
    if name in locks:
        row=locks[name];assert names[row['nCtrlParent']]==order[i-1],(name,names[row['nCtrlParent']])
        length=math.sqrt(sum(x*x for x in row['vOffset']));assert abs(length-rest)<.002,(name,length,rest)
        for axis in ((1,0,0),(0,1,0),(0,0,1)):
            for degrees in (0,90,179,180,-180,270,360):
                radians=math.radians(degrees)/2;q=[x*math.sin(radians) for x in axis]+[math.cos(radians)]
                moved=rotate(q,row['vOffset']);error=abs(math.sqrt(sum(x*x for x in moved))-rest)
                assert error<.002,(name,axis,degrees,error)
        stress.append({'bone':name,'maximum_rest_length_error_source_units':abs(length-rest)})
    else:assert name==order[1] and name in static
assert len(stress)==39
for root in plan['sleeve_rotation_locked_roots']:
    assert names.index(root)<fe['m_nRotLockStaticNodes'],root
for name in oldnames:
    if not name.startswith(('iv_cloth_cape_','$cciv_cloth_cape_')):continue
    i=names.index(name);j=oldnames.index(name)
    assert fe['m_NodeIntegrator'][i]==oldfe['m_NodeIntegrator'][j],name
    assert fe['m_NodeInvMasses'][i]==oldfe['m_NodeInvMasses'][j],name
for name in ('iv_cloth_sleeve_L_0_1','iv_cloth_sleeve_L_0_2','iv_cloth_sleeve_R_0_1','iv_cloth_sleeve_R_0_2'):
    va=fe['m_NodeIntegrator'][names.index(name)]['flAnimationVertexAttraction'];assert .01<va<.06,(name,va)
assert len(fe['m_TaperedCapsuleRigids'])==8
body=next(c for c in fe['m_TaperedCapsuleRigids'] if names[c['nNode']]==order[-1]);assert body['nCollisionMask']==2
assert fe['m_NodeInvMasses'][names.index(order[-1])]>0
assert names.index(order[-1]) in fe['m_WorldCollisionNodes']
pairs={tuple(sorted(names[i] for i in r['nNode'])):r for r in fe['m_Rods']}
for x,y in itertools.combinations(plan['self_separation_stations'],2):
    row=pairs[tuple(sorted((x,y)))];assert row['flMinDist']>=1.099,(x,y,row)
owned={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')}
if PAYLOAD.exists():assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')}==owned
for name in owned:
    out=PAYLOAD/name;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2((GAME if name==MODEL else BASE)/name,out)
for name in owned-{MODEL}:assert (BASE/name).read_bytes()==(PAYLOAD/name).read_bytes(),name
tree=ast.parse((ROOT/'scripts/stage_compiled_candidate.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='base_resources')
scope={'LIVE':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),'struct':struct}
exec(compile(ast.Module(body=[fn],type_ignores=[]),'index','exec'),scope);stock=scope['base_resources']()
def refs(name):
    raw=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/name)],encoding='utf8')
    return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:dependencies=list(pool.map(refs,sorted(owned)))
missing={d+'_c' for row in dependencies for d in row if d+'_c' not in owned and (d+'_c').lower() not in stock};assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+VERSION+'.vpk');resources=pack(PAYLOAD,vpk)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify
(ROOT/'reports/v15_vpk_verify.log').write_text(verify)
report={'passed':True,'version':VERSION,'resources':resources,'native_reference':plan['reference'],
        'legacy_tidehunter_physics_removed':True,'tail_render_chain_bones':41,'tail_fixed_input_positions':2,
        'tail_parent_space_length_locks':39,'length_lock_rotation_cases':21,'length_lock_samples':len(stress)*21,
        'maximum_length_lock_bind_error_m':max(r['maximum_rest_length_error_source_units'] for r in stress)/39.37007874,
        'sleeve_fixed_rotation_roots':4,'cape_physics_integrators_and_masses_unchanged':True,
        'native_tail_core_separation_pairs':10,'moving_body_core_capsule':True,
        'physics_nodes':fe['m_nNodeCount'],'dynamic_physics_nodes':fe['m_nNodeCount']-fe['m_nStaticNodes'],
        'physics_rods':len(fe['m_Rods']),'world_bind_position_error_m':world_position_error/39.37007874,
        'unchanged_other_resources_including_spin_and_orbit':True,'missing_dependencies':[],
        'stress_scope':'Compiled fixed-offset transform checks, not execution of Rubikon physics or collision.',
        'physics_engine_executed_offline':False,'live_game_tested':False,'published':False,
        'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest()}
(ROOT/'reports/v15_native_stability_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
review=ROOT/'staging/v15_review_game';review.mkdir(parents=True,exist_ok=True)
(review/'gameinfo.gi').write_text((ROOT/'staging/v14_review_game/gameinfo.gi').read_text().replace('v14_compiled','v15_compiled'))
print(json.dumps({k:v for k,v in report.items() if k!='resources'},indent=2));print('PACKAGED',vpk.with_suffix('.zip'))
