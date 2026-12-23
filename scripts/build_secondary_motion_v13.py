"""Package corrected native secondary motion and only the Persona second jump."""
import ast,hashlib,json,math,re,shutil,struct,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from package_dmm import pack
from inspect_secondary_motion import read

CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
BASE=ROOT/'staging/v12_compiled';PAYLOAD=ROOT/'staging/v13_compiled'
GAME=ROOT.parent/'tools/Reduced_CSDK_13/game/citadel_addons/invoker_rem_physics13_canonical'
MODEL='models/heroes_wip/familiar/familiar_wip.vmdl_c'
JUMP_GRAPH='animgraphs/animgraph2/hero/hero_jump_inair.vnmgraph+familiar.vnmgraph_c'
JUMP_CLIP='models/invoker_rem/v10/double_jump.vnmclip_c'
VERSION='0.1.0-runtime-test.13-secondary-motion'

oldmodel=json.loads((ROOT/'reports/secondary_motion_custom_model.json').read_text())
oldfe=json.loads((ROOT/'reports/secondary_motion_custom_physics.json').read_text())['m_pFeModel']
newmodel=read(GAME/MODEL,'DATA');newphys=read(GAME/MODEL,'PHYS');fe=newphys['m_pFeModel']
assert newmodel['m_animGraph2Refs']==oldmodel['m_animGraph2Refs']
assert newmodel['m_vecNmSkeletonRefs']==oldmodel['m_vecNmSkeletonRefs']
oldsk=oldmodel['m_modelSkeleton'];newsk=newmodel['m_modelSkeleton']
assert set(newsk['m_boneName'])==set(oldsk['m_boneName'])
for name in oldsk['m_boneName']:
    i=oldsk['m_boneName'].index(name);j=newsk['m_boneName'].index(name)
    a=oldsk['m_nParent'][i];b=newsk['m_nParent'][j]
    assert (oldsk['m_boneName'][a] if a>=0 else None)==(newsk['m_boneName'][b] if b>=0 else None),name
    for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
        x,y=oldsk[key][i],newsk[key][j]
        error=max(abs(a-b) for a,b in zip(x,y)) if isinstance(x,list) else abs(x-y)
        assert error<.001,(name,key,error)
oldmeta=parse_kv3(oldmodel['m_modelInfo']['m_keyValueText'])
newmeta=parse_kv3(newmodel['m_modelInfo']['m_keyValueText'])
for key in ('BoneConstraintList','AttachmentCameraData','cloth_ground_plane'):
    assert newmeta.get(key)==oldmeta.get(key),(key,'changed')
names=fe['m_CtrlName'];oldnames=oldfe['m_CtrlName']
frames={names[r['nNode']]:r for r in fe['m_NodeBases']}
garments=[n for n in oldnames if n.startswith('iv_cloth_')]
dragon=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
drivers=dragon['bones']+[p['name'] for p in dragon['body_probes']]
assert len(garments)==52 and all(n in frames for n in garments)
assert all(n in frames for n in drivers[1:]) and len(frames)==58
assert len(fe['m_CtrlOffsets'])==156
garment_attraction=[]
for name in garments:
    i=names.index(name);j=oldnames.index(name)
    if fe['m_NodeInvMasses'][i]<=0:continue
    new=fe['m_NodeIntegrator'][i];old=oldfe['m_NodeIntegrator'][j]
    assert new['flAnimationVertexAttraction']<.04
    assert old['flAnimationVertexAttraction']>.9
    garment_attraction.append({'bone':name,'old':old['flAnimationVertexAttraction'],'new':new['flAnimationVertexAttraction']})
assert len(garment_attraction)==39
for name in drivers[1:]:
    i=names.index(name);j=oldnames.index(name)
    assert abs(fe['m_NodeInvMasses'][i]/oldfe['m_NodeInvMasses'][j]-1)<.005
    assert i in fe['m_WorldCollisionNodes'],name
for a,b in zip(dragon['bones'],dragon['bones'][1:]):
    i=names.index(b);p=fe['m_SkelParents'][i]
    assert names[p]==a,(b,names[p])
for row in fe['m_CtrlOsOffsets']:
    assert names[row['nCtrlChild']]==names[row['nCtrlParent']]+'_side'

def rod_map(cloth):
    result={}
    for row in cloth['m_Rods']:
        pair=tuple(sorted(cloth['m_CtrlName'][i] for i in row['nNode']))
        if not all(n.startswith(('iv_drag_','iv_guard_')) for n in pair):continue
        if pair not in result:result[pair]=dict(row)
        else:
            # Multiple guards can constrain the same pair; compare their
            # combined permitted interval rather than the compiler's row order.
            result[pair]['flMinDist']=max(result[pair]['flMinDist'],row['flMinDist'])
            result[pair]['flMaxDist']=min(result[pair]['flMaxDist'],row['flMaxDist'])
    return result
oldrods=rod_map(oldfe);newrods=rod_map(fe)
for pair,row in oldrods.items():
    assert pair in newrods,pair
    new=newrods[pair]
    assert abs(new['flMinDist']-row['flMinDist'])<.002 and abs(new['flMaxDist']-row['flMaxDist'])<.002,(pair,row,new)
for name,row in frames.items():
    assert all(0<=row[key]<fe['m_nNodeCount'] for key in ('nNodeX0','nNodeX1','nNodeY0','nNodeY1'))
    assert row['nNodeX0']!=row['nNodeX1'] and row['nNodeY0']!=row['nNodeY1'],name
assert len(fe['m_TaperedCapsuleRigids'])==7 and len(fe['m_AnimStrayRadii'])==156
assert max(r['flMaxDist'] for r in fe['m_AnimStrayRadii'])<=5.001
mass=json.loads((ROOT/'reports/v13_dragon_mass_calibration.json').read_text());assert mass['passed']

owned={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')}|{JUMP_GRAPH,JUMP_CLIP}
if PAYLOAD.exists():assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')}<=owned
for path in owned:
    source=(GAME/MODEL if path==MODEL else (ROOT/'staging/v10_compiled'/path if path in (JUMP_GRAPH,JUMP_CLIP) else BASE/path))
    dest=PAYLOAD/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
for path in owned-{MODEL,JUMP_GRAPH,JUMP_CLIP}:assert (PAYLOAD/path).read_bytes()==(BASE/path).read_bytes(),path
assert {p for p in owned if p.endswith('.vnmgraph_c')}=={JUMP_GRAPH}
assert {p for p in owned if p.endswith('.vnmclip_c')}=={JUMP_CLIP}
assert not any(p.endswith('.vnmskel_c') for p in owned)
graph=read(PAYLOAD/JUMP_GRAPH,'DATA');clip=read(PAYLOAD/JUMP_CLIP,'DATA')
paths=[]
for node in graph['m_nodes']:
    if node['_class']=='CNmClipNode::CDefinition' and graph['m_resources'][node['m_nDataSlotIdx']]==JUMP_CLIP.removesuffix('_c'):
        paths.append(graph['m_nodePaths'][node['m_nNodeIdx']])
assert len(paths)==1 and 'jump_air' in paths[0].lower(),paths
assert 'models/heroes_wip/familiar/clips/jump_ground.vnmclip' in graph['m_resources']
assert clip['m_nNumFrames']==89 and abs(clip['m_flDuration']-2.9333)<.001 and not clip['m_bIsAdditive']

tree=ast.parse((ROOT/'scripts/stage_compiled_candidate.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='base_resources')
scope={'LIVE':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),'struct':struct}
exec(compile(ast.Module(body=[fn],type_ignores=[]),'index','exec'),scope);stock=scope['base_resources']()
def refs(path):
    raw=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/path)],encoding='utf8')
    return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:deps=list(pool.map(refs,sorted(owned)))
missing={d+'_c' for row in deps for d in row if d+'_c' not in owned and (d+'_c').lower() not in stock}
assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+VERSION+'.vpk');resources=pack(PAYLOAD,vpk)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify
(ROOT/'reports/v13_vpk_verify.log').write_text(verify)
report={'passed':True,'version':VERSION,'resources':resources,'physics_nodes':fe['m_nNodeCount'],
        'dynamic_physics_nodes':fe['m_nNodeCount']-fe['m_nStaticNodes'],'garment_rotation_frames':52,
        'dragon_rotation_frames':6,'old_rotation_frames':len(oldfe['m_NodeBases']),
        'garment_attraction_comparison':garment_attraction,'dragon_rod_bounds_preserved':len(oldrods),
        'tail_length_skin_constraints_preserved':True,'skeleton_names_parents_bind_transforms_preserved':True,
        'physics_body_capsules':7,'cloth_max_displacement_source_units':5.,
        'custom_animation_resources':[JUMP_GRAPH,JUMP_CLIP],'second_jump_node':paths[0],
        'stock_locomotion_and_ranged_preserved':True,'orb_materials_icons_other_base_resources_byte_identical':True,
        'missing_dependencies':[],'live_game_tested':False,'physics_engine_executed_offline':False,'published':False,
        'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest()}
(ROOT/'reports/v13_secondary_motion_audit.json').write_text(json.dumps(report,indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
review=ROOT/'staging/v13_review_game';review.mkdir(parents=True,exist_ok=True)
(review/'gameinfo.gi').write_text('"GameInfo"\n{\n game "citadel"\n FileSystem\n {\n  SearchPaths\n  {\n   Game "'+PAYLOAD.as_posix()+'"\n   Game "F:/SteamLibrary/steamapps/common/Deadlock/game/citadel"\n   Game "F:/SteamLibrary/steamapps/common/Deadlock/game/core"\n  }\n }\n}\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('resources','garment_attraction_comparison')},indent=2))
print('PACKAGED',vpk.with_suffix('.zip'),len(resources),'resources')
