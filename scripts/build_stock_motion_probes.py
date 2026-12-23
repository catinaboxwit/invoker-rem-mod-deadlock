"""Isolated A/B builds: stock Rem animation, with/without procedural rig.

Never installs into Steam or modifies the main addon/authoring scene.
"""
import ast,copy,hashlib,json,re,shutil,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize
from package_dmm import pack
SDK=ROOT.parent/'tools/Reduced_CSDK_13';CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
LIVE=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')
MODEL='models/heroes_wip/familiar/familiar_wip.vmdl_c'
baseline=ROOT/'staging/runtime_compiled'
# Reuse the read-only VPK index reader without executing its staging script.
tree=ast.parse((ROOT/'scripts/stage_compiled_candidate.py').read_text())
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='base_resources')
import struct
scope={'LIVE':LIVE,'struct':struct};exec(compile(ast.Module(body=[fn],type_ignores=[]),'vpk_index','exec'),scope)
stock=scope['base_resources']()
source=ROOT/'staging/content/models/heroes_wip/familiar/familiar_wip.vmdl'
original=parse_kv3(source.read_text());header=source.read_text().split('-->',1)[0]+'-->'
results=[]
def read(path,block='DATA'):
    raw=subprocess.check_output([str(CLI),'-i',str(path),'-b',block],encoding='utf-8').split(f'--- Data for block "{block}" ---')[1]
    raw=re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),raw,flags=re.S)
    return parse_kv3(re.sub(r'#\[.*?\]','[]',raw,flags=re.S))
expected=read(ROOT/'assets/rem/patch_20261105/familiar_wip.vmdl_c')
for name,procedural in [('stock-motion',True),('stock-motion-no-procedural',False)]:
    addon='invoker_rem_probe_'+name.replace('-','_')
    content=SDK/'content/citadel_addons'/addon;game=SDK/'game/citadel_addons'/addon
    shutil.copytree(ROOT/'staging/content',content,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.vnmgraph','*.vnmskel','*.vnmclip'))
    # Provide compiled materials/dependencies, but no custom animation runtime.
    for p in baseline.rglob('*_c'):
        rel=p.relative_to(baseline)
        if p.suffix in ('.vnmgraph_c','.vnmskel_c','.vnmclip_c') or rel.as_posix()==MODEL:continue
        target=game/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
    doc=copy.deepcopy(original);nodes=doc['rootNode']['children']
    graph_list=next(n for n in nodes if n['_class']=='AnimGraph2List')
    graph_list['children']=[{'_class':'DefaultAnimGraph2','filename':expected['m_animGraph2Refs'][0]['m_hGraph']},{'_class':'AnimGraph2','name':'ui','filename':expected['m_animGraph2Refs'][1]['m_hGraph']}]
    if not procedural:
        nodes[:]=[n for n in nodes if not n['_class'].startswith(('Cloth','Softbody')) and n['_class'] not in ('ImportedCloth','AnimConstraintList')]
    text=header+'\n'+serialize(doc)+'\n'
    # Preserve actual resource typing in metadata.
    text=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',text)
    model_source=content/MODEL.removesuffix('_c');model_source.parent.mkdir(parents=True,exist_ok=True);model_source.write_text(text,encoding='utf-8')
    log=ROOT/f'reports/v8_{name}_compile.log'
    with log.open('w',encoding='utf-8') as stream:
        run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(model_source),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow'],stdout=stream,stderr=subprocess.STDOUT)
    raw=log.read_text()
    assert run.returncode==0 and not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation',raw,re.I),log
    rebuilt=read(game/MODEL)
    assert rebuilt['m_animGraph2Refs']==expected['m_animGraph2Refs']
    assert rebuilt['m_vecNmSkeletonRefs']==expected['m_vecNmSkeletonRefs']
    sk=rebuilt['m_modelSkeleton'];reference=read(baseline/MODEL)['m_modelSkeleton']
    assert set(sk['m_boneName'])==set(reference['m_boneName'])
    for bone in reference['m_boneName']:
        i=sk['m_boneName'].index(bone);j=reference['m_boneName'].index(bone)
        p=sk['m_nParent'][i];q=reference['m_nParent'][j]
        assert (sk['m_boneName'][p] if p>=0 else None)==(reference['m_boneName'][q] if q>=0 else None),bone
        for k in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
            a,b=sk[k][i],reference[k][j]
            error=max(abs(x-y) for x,y in zip(a,b)) if isinstance(a,list) else abs(a-b)
            assert error<.001,(bone,k,error)
    meta=parse_kv3(rebuilt['m_modelInfo']['m_keyValueText'])
    assert meta['AttachmentCameraData']==parse_kv3(expected['m_modelInfo']['m_keyValueText'])['AttachmentCameraData']
    if not procedural:
        assert not meta.get('BoneConstraintList')
        assert not read(game/MODEL,'PHYS').get('m_pFeModel')
    else:assert read(game/MODEL,'PHYS')['m_pFeModel']['m_nNodeCount']==102
    queue=[MODEL]+[r['override'] for r in json.loads((ROOT/'config/runtime_helper.json').read_text())]+[r['override'] for r in json.loads((ROOT/'config/runtime_icons.json').read_text())]
    own=set();external=set();missing=set()
    while queue:
        path=queue.pop()
        if path in own:continue
        file=game/path
        if not file.exists():missing.add(path);continue
        own.add(path)
        summary=subprocess.check_output([str(CLI),'-i',str(file)],encoding='utf-8')
        for dependency in re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',summary,re.M):
            dep=dependency+'_c'
            custom=dependency.startswith(('models/invoker_rem/','materials/models/invoker_rem/','models/heroes_wip/familiar/familiar_wip/'))
            if dep.lower() in stock and not custom:external.add(dep)
            elif (game/dep).exists():queue.append(dep)
            else:missing.add(dep)
    assert not missing,missing
    assert not any(p.endswith(('.vnmgraph_c','.vnmskel_c','.vnmclip_c')) for p in own)
    payload=ROOT/'staging/diagnostics'/name
    if payload.exists():
        assert {p.relative_to(payload).as_posix() for p in payload.rglob('*_c')}==own,'Do not mix probe payloads.'
    for p in own:
        dest=payload/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(game/p,dest)
    version='0.1.0-runtime-test.8-'+name;vpk=ROOT/'dist'/('young_invoker_rem_'+version+'.vpk')
    resources=pack(payload,vpk)
    with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
    verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf-8');assert 'Success.' in verify
    (ROOT/f'reports/v8_{name}_vpk_verify.log').write_text(verify)
    info={'version':version,'diagnostic':True,'procedural_rig_enabled':procedural,'animation_bindings':'Unmodified installed-game Rem graphs and sampling skeleton; no custom graph/clip/skeleton overrides included.','stock_graphs':rebuilt['m_animGraph2Refs'],'resources':resources,'stock_references':sorted(external),'missing_dependencies':[],'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'game_tested':False,'published':False}
    vpk.with_suffix('.manifest.json').write_text(json.dumps(info,indent=2));results.append({k:v for k,v in info.items() if k not in ('resources','stock_references')})
    print('BUILT',version,len(own),'resources,',len(external),'stock references',flush=True)
(ROOT/'reports/v8_stock_motion_probes.json').write_text(json.dumps(results,indent=2))
