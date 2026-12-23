"""Read-only release/package/structural cost audit against installed game files."""
import collections,concurrent.futures,copy,hashlib,json,math,re,struct,subprocess,zipfile
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3
from audit_installed_animation import entries,read_entry
from inspect_secondary_motion import read,CLI
from cloth_pose46 import Gltf

BASE=ROOT/'staging/v96_compiled';OUT=ROOT/'reports/release96';OUT.mkdir(exist_ok=True);CACHE=OUT/'parsed';CACHE.mkdir(exist_ok=True)
GAME=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game');archives=[GAME/'citadel/pak01_dir.vpk',GAME/'core/pak01_dir.vpk'];indices=[entries(p) for p in archives];owned={p.relative_to(BASE).as_posix() for p in BASE.rglob('*') if p.is_file()};stock=set(indices[0])|set(indices[1]);hero='models/heroes_wip/familiar/familiar_wip.vmdl_c'
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(n,native=False):
    if n in owned and not native:return (BASE/n).read_bytes()
    for a,i in zip(archives,indices):
        if n in i:return read_entry(a,i[n])
    raise FileNotFoundError(n)
def refs(blob):
    _,header,_,offset,count=struct.unpack_from('<IHHII',blob);assert header==12;out=[]
    for i in range(count):
        at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',blob,at)
        if tag!=b'RERL':continue
        b=blob[at+4+rel:at+4+rel+size];off,num=struct.unpack_from('<II',b)
        for j in range(num):
            at=off+j*16;_,rel=struct.unpack_from('<QI',b,at);start=at+8+rel;out.append(b[start:b.index(0,start)].decode().lower()+'_c')
    return out
def parse(n,block='DATA',native=False):
    blob=raw(n,native);key=sha(blob)+block;cache=CACHE/(key+'.json')
    if cache.exists():return json.loads(cache.read_text())
    path=BASE/n
    if native or n not in owned:
        path=OUT/'resolved'/('stock' if native else 'game')/n;path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(blob)
    d=read(path,block);cache.write_text(json.dumps(d));return d
def texture(n):
    blob=raw(n);cache=CACHE/(sha(blob)+'texture.json')
    if cache.exists():return json.loads(cache.read_text())
    text=subprocess.check_output([str(CLI),'-i',str(BASE/n),'-b','DATA'],encoding='utf8');v={k:int(re.search(r'^'+k+r'\s*=\s*(\d+)',text,re.M)[1]) for k in ('Width','Height','Depth','NumMipLevels')};v.update(format=re.search(r'^Format\s*=.*\((.*?)\)',text,re.M)[1],all_mip_buffer_bytes=sum(map(int,re.findall(r'Mip level \d+ - buffer size: (\d+)',text))),disk_bytes=len(blob),path=n);cache.write_text(json.dumps(v));return v
dependencies={n:refs(raw(n)) for n in sorted(owned)};incoming=collections.defaultdict(list)
for n,rr in dependencies.items():
    for r in rr:incoming[r].append(n)
missing=sorted({r for rr in dependencies.values() for r in rr if r not in owned|stock});cycles=[];done=set();stack=[]
def visit(n):
    if n in stack:cycles.append(stack[stack.index(n):]+[n]);return
    if n in done:return
    stack.append(n)
    for r in dependencies[n]:
        if r in owned:visit(r)
    stack.pop();done.add(n)
for n in sorted(owned):visit(n)
# A private texture without any compiled incoming reference is a safe orphan
# candidate. Do not treat stock override files or voices as orphaned roots.
orphans=[{'path':n,'bytes':len(raw(n))} for n in sorted(owned) if n.endswith('.vtex_c') and n not in stock and not incoming[n]]
print('References checked; texture orphans',len(orphans),flush=True)
typed={e:sorted(n for n in owned if n.endswith(e)) for e in ('.vmdl_c','.vpcf_c','.vmat_c','.vtex_c')}
def get(n):return n,parse(n)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:models=dict(pool.map(get,typed['.vmdl_c']));particles=dict(pool.map(get,typed['.vpcf_c']));materials=dict(pool.map(get,typed['.vmat_c']));textures=list(pool.map(texture,typed['.vtex_c']))
print('Parsed all models/particles/materials/textures',flush=True)
# Resolve all actual graph references, including stock graph children.
graphs={};pending={n for n in owned if n.endswith('.vnmgraph_c')}
for d in models.values():pending.update(x['m_hGraph']+'_c' for x in d.get('m_animGraph2Refs',[]) if x.get('m_hGraph'))
while pending:
    batch=sorted(pending-set(graphs));pending=set()
    if not batch:break
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(get,batch))
    for n,d in rows:graphs[n]=d;pending.update(r+'_c' for r in d.get('m_resources',[]) if r.endswith('.vnmgraph') and r+'_c' not in graphs)
graph_errors=[];clip_pairs=set();graph_nodes=0
for n,g in graphs.items():
    ids={v['m_nNodeIdx'] for v in g['m_nodes']};assert len(ids)==len(g['m_nodes']) and g['m_nRootNodeIdx'] in ids;graph_nodes+=len(ids)
    for slot in g.get('m_referencedGraphSlots',[]):
        ix=slot['m_dataSlotIdx']
        if ix==-1:continue
        assert 0<=ix<len(g['m_resources']);target=g['m_resources'][ix]+'_c';other=graphs[target]
        if g['m_skeleton']!=other['m_skeleton'] and other['m_skeleton'] not in g.get('m_supportedSecondarySkeletons',[]):graph_errors.append({'graph':n,'referenced_graph':target,'graph_skeleton':g['m_skeleton'],'referenced_skeleton':other['m_skeleton']})
    for node in g['m_nodes']:
        if node['_class']=='CNmClipNode::CDefinition' and node['m_nDataSlotIdx']!=-1:
            ix=node['m_nDataSlotIdx'];assert 0<=ix<len(g['m_resources']);clip=g['m_resources'][ix]+'_c'
            if clip in owned:clip_pairs.add((n,clip,g['m_skeleton']))
clip_errors=[]
for graph,clip,skeleton in sorted(clip_pairs):
    d=parse(clip);assert d['m_nNumFrames']>0 and math.isfinite(d['m_flDuration']) and d['m_flDuration']>0
    if d['m_skeleton']!=skeleton:clip_errors.append({'graph':graph,'clip':clip,'expected':skeleton,'actual':d['m_skeleton']})
native=parse(hero,native=True);custom=models[hero];np_=parse(hero,'PHYS',True);cp=parse(hero,'PHYS');native_meta=parse_kv3(native['m_modelInfo']['m_keyValueText']);custom_meta=parse_kv3(custom['m_modelInfo']['m_keyValueText']);metadata={k:native_meta[k]==custom_meta.get(k) for k in native_meta if k!='BoneConstraintList'}
def physics(d):
    f=d.get('m_pFeModel',{});return {'nodes':f.get('m_nNodeCount',0),'static_nodes':f.get('m_nStaticNodes',0),'dynamic_nodes':f.get('m_nNodeCount',0)-f.get('m_nStaticNodes',0),'extra_iterations':f.get('m_nExtraIterations',0),'rods':len(f.get('m_Rods',[])),'capsules':len(f.get('m_TaperedCapsuleRigids',[])),'boxes':len(f.get('m_BoxRigids',[])),'world_collision_nodes':len(f.get('m_WorldCollisionNodes',[]))}
body=Gltf(ROOT/'assets/compiled_review/v96_garments.gltf');mesh_checks=[]
for p in body.primitives:
    tri=p['positions'][p['faces']];areas=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2;weights=p['weights'][p['used']];assert np.isfinite(tri).all() and np.isfinite(weights).all();assert np.max(abs(weights.sum(1)-1))<2e-6
    mesh_checks.append({'material':p['material'],'triangles':len(tri),'used_vertices':len(p['used']),'degenerate_triangles_area_below_1e12':int((areas<1e-12).sum())})
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:stock_meshes=list(pool.map(lambda b:parse(hero,b,True),['MDAT']))
def walk(d):
    if isinstance(d,dict):
        yield d
        for v in d.values():yield from walk(v)
    elif isinstance(d,list):
        for v in d:yield from walk(v)
particle_rows=[];light_rows=[]
for n,d in particles.items():
    classes=collections.Counter(x.get('_class') for x in walk(d));renderers=[x for x in d.get('m_Renderers',[])];particle_rows.append({'path':n,'max_particles':d.get('m_nMaxParticles'),'child_systems':len(d.get('m_Children',[])),'pre_emit_operators':len(d.get('m_PreEmissionOperators',[])),'operators':len(d.get('m_Operators',[])),'renderers':renderers})
    for x in walk(d):
        if 'light' in str(x.get('_class','')).lower():light_rows.append({'path':n,'operator':x})
dupes=collections.defaultdict(list)
for n in typed['.vtex_c']:dupes[sha(raw(n))].append(n)
duplicates=[{'paths':v,'one_copy_bytes':len(raw(v[0])),'redundant_disk_bytes':len(raw(v[0]))*(len(v)-1)} for v in dupes.values() if len(v)>1]
pkg=json.loads((ROOT/'reports/v96_package_audit.json').read_text());zip_path=Path(pkg['modsite_zip']);vpk=ROOT/'dist'/('young_invoker_rem_'+pkg['version']+'.vpk');assert sha(zip_path.read_bytes())==pkg['modsite_zip_sha256'] and sha(vpk.read_bytes())==pkg['vpk_sha256'];idx=entries(vpk);assert set(idx)==owned
with zipfile.ZipFile(zip_path) as z:assert z.testzip() is None and z.read('young_invoker_rem_build96.vpk')==vpk.read_bytes()
for n in owned:assert read_entry(vpk,idx[n])==raw(n)
report={'build':96,'offline_only':True,'installed_game_build':'26546669','resources':len(owned),'package_verified':True,'missing_dependencies':missing,'dependency_cycles':cycles,'private_texture_orphans':orphans,'orphan_texture_bytes':sum(r['bytes'] for r in orphans),'duplicate_texture_bytes':sum(r['redundant_disk_bytes'] for r in duplicates),'duplicate_textures':duplicates,'textures':textures,'all_texture_mip_buffer_bytes':sum(t['all_mip_buffer_bytes'] for t in textures),'all_texture_disk_bytes':sum(t['disk_bytes'] for t in textures),'stock_hero_file_bytes':len(raw(hero,True)),'custom_hero_file_bytes':len(raw(hero)),'stock_bones':len(native['m_modelSkeleton']['m_boneName']),'custom_bones':len(custom['m_modelSkeleton']['m_boneName']),'custom_lod_switch_distances':custom['m_lodGroupSwitchDistances'],'stock_lod_switch_distances':native['m_lodGroupSwitchDistances'],'stock_mesh_draws':[{'indices':x.get('m_nIndexCount'),'material':x.get('m_material')} for x in walk(stock_meshes) if 'm_nIndexCount' in x],'custom_meshes':mesh_checks,'physics_stock':physics(np_),'physics_custom':physics(cp),'hero_native_metadata_matches':metadata,'hero_native_graph_refs_match':native['m_animGraph2Refs']==custom['m_animGraph2Refs'],'graphs_checked':len(graphs),'graph_nodes_checked':graph_nodes,'graph_skeleton_errors':graph_errors,'custom_clip_pairs_checked':len(clip_pairs),'clip_skeleton_errors':clip_errors,'particles':particle_rows,'particle_light_operators':light_rows,'total_animation_constraints':len(custom_meta['BoneConstraintList']),'pose_space_constraints':[{'name':x.get('m_name'),'samples':len(x.get('m_inputList',[])),'slaves':len(x.get('m_slaves',[]))} for x in custom_meta['BoneConstraintList'] if x['_class']=='CBoneConstraintPoseSpaceBone'],'global_override_paths':sorted(n for n in owned if n in stock and not any(k in n for k in ('familiar','invoker_rem'))),'runtime_frame_time_measured':False}
(OUT/'audit.json').write_text(json.dumps(report,indent=2));print('AUDIT96 complete',json.dumps({k:report[k] for k in ('resources','orphan_texture_bytes','duplicate_texture_bytes','all_texture_mip_buffer_bytes','stock_bones','custom_bones','physics_stock','physics_custom','graph_skeleton_errors','clip_skeleton_errors')},indent=2),flush=True)
