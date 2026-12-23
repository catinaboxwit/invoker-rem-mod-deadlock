"""Read-only Build.44 audit against installed Deadlock build 26546669."""
import argparse,collections,concurrent.futures,hashlib,json,math,re,struct,subprocess,zipfile,copy
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from audit_installed_animation import entries,read_entry
from inspect_secondary_motion import read,CLI

parser=argparse.ArgumentParser();parser.add_argument('--build',type=int,choices=[44,45],default=44);BUILD=parser.parse_args().build
BASE=ROOT/f'staging/v{BUILD}_compiled';OUT=ROOT/'assets/startup_audit_20261113';OUT.mkdir(exist_ok=True)
GAME=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game');archives=[GAME/'citadel/pak01_dir.vpk',GAME/'core/pak01_dir.vpk'];indices=[entries(p) for p in archives];owned={p.relative_to(BASE).as_posix() for p in BASE.rglob('*') if p.is_file()}
def raw(name):
    if name in owned:return (BASE/name).read_bytes()
    for archive,index in zip(archives,indices):
        if name in index:return read_entry(archive,index[name])
    raise FileNotFoundError(name)
def refs(blob):
    _,header,version,offset,count=struct.unpack_from('<IHHII',blob);assert header==12 and count<1000;out=[]
    for i in range(count):
        at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',blob,at)
        if tag!=b'RERL':continue
        start=at+4+rel;block=blob[start:start+size];off,n=struct.unpack_from('<II',block)
        for j in range(n):
            pos=off+j*16;_,relative=struct.unpack_from('<QI',block,pos);begin=pos+8+relative;end=block.index(0,begin);out.append(block[begin:end].decode())
    return out
dependencies={n:refs(raw(n)) for n in sorted(owned)};available=owned|set(indices[0])|set(indices[1]);missing=sorted({r+'_c' for rows in dependencies.values() for r in rows if r+'_c' not in available})
# Dependencies loaded from the payload must not recursively require themselves.
cycles=[];done=set();stack=[]
def visit(n):
    if n in stack:
        cycles.append(stack[stack.index(n):]+[n]);return
    if n in done:return
    stack.append(n)
    for r in dependencies[n]:
        if r+'_c' in owned:visit(r+'_c')
    stack.pop();done.add(n)
for n in sorted(owned):visit(n)

cache={}
def data(n):
    if n in cache:return cache[n]
    path=BASE/n if n in owned else OUT/'resolved'/n
    if n not in owned:path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw(n))
    d=read(path,'DATA');cache[n]=d;return d
# Follow the actual hero/UI/helper graph references, including stock graphs.
models={n:data(n) for n in owned if n.endswith('.vmdl_c')};pending={n for n in owned if n.endswith('.vnmgraph_c')}
for d in models.values():pending.update(x['m_hGraph']+'_c' for x in d.get('m_animGraph2Refs',[]) if x.get('m_hGraph'))
graphs={};graphmissing=[]
while pending:
    batch=sorted(pending-set(graphs));pending=set()
    if not batch:break
    def get(n):
        try:return n,data(n)
        except FileNotFoundError:return n,None
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(get,batch))
    for n,d in rows:
        if d is None:graphmissing.append(n);continue
        graphs[n]=d;pending.update(v+'_c' for v in d.get('m_resources',[]) if v.endswith('.vnmgraph') and v+'_c' not in graphs)

grapherrors=[];clip_pairs=set()
for name,g in sorted(graphs.items()):
    ids={n['m_nNodeIdx'] for n in g['m_nodes']};assert len(ids)==len(g['m_nodes']) and g['m_nRootNodeIdx'] in ids
    assert len(g.get('m_nodePaths',[]))==len(g['m_nodes'])
    for slot in g.get('m_referencedGraphSlots',[]):
        assert slot['m_nNodeIdx'] in ids,(name,slot)
        if slot['m_dataSlotIdx']==-1:continue
        assert 0<=slot['m_dataSlotIdx']<len(g['m_resources']),(name,slot)
        target=g['m_resources'][slot['m_dataSlotIdx']]+'_c'
        if target not in graphs:continue
        other=graphs[target]
        if g['m_skeleton']!=other['m_skeleton'] and other['m_skeleton'] not in g.get('m_supportedSecondarySkeletons',[]):grapherrors.append({'graph':name,'referenced_graph':target,'graph_skeleton':g['m_skeleton'],'referenced_skeleton':other['m_skeleton']})
    for node in g['m_nodes']:
        if node['_class']=='CNmClipNode::CDefinition':
            slot=node['m_nDataSlotIdx']
            if slot==-1:continue # Native graphs can intentionally leave a clip slot unbound.
            assert 0<=slot<len(g['m_resources']);clip=g['m_resources'][slot]+'_c'
            if clip in owned:clip_pairs.add((name,clip,g['m_skeleton']))
cliperrors=[];clipchecks=[]
for graph,clip,skeleton in sorted(clip_pairs):
    d=data(clip);assert d['m_nNumFrames']>0 and math.isfinite(d['m_flDuration']) and d['m_flDuration']>0
    if d['m_skeleton']!=skeleton:cliperrors.append({'graph':graph,'clip':clip,'graph_skeleton':skeleton,'clip_skeleton':d['m_skeleton']})
    clipchecks.append({'clip':clip,'frames':d['m_nNumFrames'],'duration':d['m_flDuration'],'skeleton':d['m_skeleton']})

hero='models/heroes_wip/familiar/familiar_wip.vmdl_c';stockpath=OUT/'stock'/hero;stock=data(hero);native=read(stockpath,'DATA');mk=parse_kv3(stock['m_modelInfo']['m_keyValueText']);nk=parse_kv3(native['m_modelInfo']['m_keyValueText']);keys=[k for k in nk if k!='BoneConstraintList'];metadata={k:nk[k]==mk.get(k) for k in keys};assert all(metadata.values());assert native['m_animGraph2Refs']==stock['m_animGraph2Refs']
nativebone=native['m_modelSkeleton'];custombone=stock['m_modelSkeleton'];normalize=lambda n:n.replace('$cloth_','_cloth_');missingbones=sorted(set(map(normalize,nativebone['m_boneName']))-set(map(normalize,custombone['m_boneName'])));assert not missingbones,missingbones
attachments=[]
for path in [BASE/hero,stockpath]:attachments.append({r['key']:r['value'] for r in read(path,'MDAT')['m_attachments']})
criticalattachments={row['attachment_name'] for row in nk.get('AttachmentCameraData',[])}|{'aim','camera'};attachmentchecks={n:attachments[0].get(n)==attachments[1][n] for n in criticalattachments if n in attachments[1]}
attachment_equivalent={}
for n in attachmentchecks:
    a=copy.deepcopy(attachments[0][n]);b=copy.deepcopy(attachments[1][n]);qa=a.pop('m_vInfluenceRotations');qb=b.pop('m_vInfluenceRotations');error=max(min(max(abs(x-y) for x,y in zip(p,q)),max(abs(x+y) for x,y in zip(p,q))) for p,q in zip(qa,qb));attachment_equivalent[n]=a==b and error<1e-6
assert all(attachment_equivalent.values())

meta=json.loads((GAME/'citadel/addons/.dmm.json').read_text());conflicts=[];enabled=[]
for modid,m in meta.get('mods',{}).items():
    if not m.get('enabled'):continue
    for filename in m.get('currentVpks',[]):
        path=GAME/'citadel/addons'/filename;index=entries(path);overlap=sorted(owned&set(index));enabled.append({'mod_id':modid,'file':filename,'original_names':m.get('originalVpkNames',[]),'overlap_count':len(overlap)})
        if 'invoker' not in ' '.join(m.get('originalVpkNames',[])).lower() and overlap:conflicts.append({'mod_id':modid,'file':filename,'shared_paths':overlap})
log=(GAME/'citadel/console.log').read_text(errors='replace');errors=[s for s in log.splitlines() if ('[Animation 2]' in s and ('Different skeleton' in s or 'Error' in s)) or ('invoker_rem' in s and ('Failed' in s or 'WARNING' in s))];(ROOT/f'reports/startup{BUILD}_relevant_console_20261113.txt').write_text('\n'.join(errors))
parse_log=(ROOT/f'reports/startup{BUILD}_resource_parse_20261113.log').read_text(errors='replace');parsererrors=[s for s in parse_log.splitlines() if re.search(r'\b(exception|failed|invalid|error|infinity)\b',s,re.I)];assert not parsererrors;assert '[2290/2290]' in parse_log
plan=json.loads((ROOT/f'config/runtime_v{BUILD}_plan.json').read_text());vpk=ROOT/'dist'/('young_invoker_rem_'+plan['version']+'.vpk');package=ROOT/f'dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build{BUILD}.zip'
with zipfile.ZipFile(package) as z:assert z.testzip() is None and z.read(f'young_invoker_rem_build{BUILD}.vpk')==vpk.read_bytes()
verification=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verification
report={'audit_completed':True,'build':BUILD,'date':'2026-11-13','game_build':'26546669','package_vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'resource_count':len(owned),'all_2290_resources_parsed':True,'parse_errors':parsererrors,'missing_direct_dependencies_against_current_game':missing,'payload_dependency_cycles':cycles,'reachable_animation_graphs_checked':len(graphs),'missing_graphs':graphmissing,'referenced_graph_skeleton_errors':grapherrors,'custom_clip_graph_skeleton_errors':cliperrors,'custom_clips_checked':clipchecks,'current_native_hero_game_metadata_preserved':metadata,'current_native_hero_graph_bindings_preserved':True,'missing_native_hero_bones':missingbones,'current_camera_aim_attachment_exact_comparisons':attachmentchecks,'current_camera_aim_attachments_equivalent_accounting_for_quaternion_sign':attachment_equivalent,'critical_global_tables':sorted(owned&{'scripts/abilities.vdata_c','scripts/heroes.vdata_c','scripts/generic_data.vdata_c'}),'startup_menu_layout_or_executable_overrides':[n for n in owned if n.startswith(('cfg/','scripts/','panorama/layout/','panorama/scripts/')) or Path(n).suffix in ('.dll','.exe','.bat','.ps1')],'zip_crc_and_vpk_verification_passed':True,'local_enabled_mods':enabled,'local_other_mod_overlaps':conflicts,'relevant_local_console_lines':errors,'user_reports_full_match_success_version_not_confirmed':True,'reporter_freeze_reproduced':False,'causal_link_of_helper_errors_to_reported_startup_freeze':'unknown','live_startup_run_performed':False,'game_or_manager_files_changed':False}
(ROOT/f'reports/startup{BUILD}_audit_20261113.json').write_text(json.dumps(report,indent=2));print('AUDIT COMPLETE: graphs',len(graphs),'clip pairs',len(clip_pairs),'missing deps',len(missing),'graph mismatches',len(grapherrors),'other mod overlaps',len(conflicts));print(json.dumps(grapherrors,indent=2))
