"""Inspect packed baseline/current rigs and global settings without modifying them."""
import concurrent.futures, hashlib, json, re
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT, parse_kv3, walk
from inspect_secondary_motion import read
from v23_native import dm, hierarchy, worlds
from cloth_pose46 import Gltf
from audit_installed_animation import entries, read_entry

OUT=ROOT/'reports/cape_investigation'
GAME=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game')
def sha(b):return hashlib.sha256(b).hexdigest()
versions=(43,44,46,56,58,59)
def get(build):
    path=OUT/f'hero_build{build}.vmdl_c'
    data=read(path,'DATA');phys=read(path,'PHYS')
    (OUT/f'build{build}_DATA.json').write_text(json.dumps(data,indent=2))
    (OUT/f'build{build}_PHYS.json').write_text(json.dumps(phys,indent=2))
    return build, (data,phys)
parsed=dict(concurrent.futures.ThreadPoolExecutor(max_workers=3).map(get, versions))
g=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf')
ref=next(p for p in g.primitives if p['material']=='invoker_kid_cape')
labels=np.full(len(ref['positions']),-1)
for ci,c in enumerate(json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())):labels[c['ids']]=ci
summary={}
for build in versions:
    plan=json.loads((ROOT/f'config/runtime_v{build}_plan.json').read_text())
    doc=parse_kv3((Path(plan['content'])/plan['hero_model']).read_text())
    d=dm.load(str(Path(plan['content'])/plan['hero_dmx']))
    model=next(e for e in d.elements if e.type=='DmeModel'); js,parents=hierarchy(model); ws=worlds(js,parents)
    chainrows={}
    for node in walk(doc):
        if node.get('_class')=='ClothChain' and re.fullmatch(r'cape_\d+',node.get('name','')):
            chainrows[node['name']]={'root_bone':node['root_bone'],'joints':node['chain']['joints']}
    source=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Cape')['currentState']
    points=np.array(source['position$0'])*.0254
    gl=points[:,[0,2,1]]*np.array([1,1,-1]);dist,ix=cKDTree(ref['positions']).query(gl)
    # Later builds changed positions; the source cape position order is retained.
    if build==43:selected=np.flatnonzero(np.isin(labels[ix],[3,4])&(dist<2e-5));baseline_selected=selected
    else:selected=baseline_selected
    names=[j.name for j in model['jointList']];ids=np.array(source['blendindices$0']).reshape(-1,4);weights=np.array(source['blendweights$0']).reshape(-1,4)
    rownames=np.array(names)[ids];iscloth=np.char.startswith(rownames.astype(str),'iv_cloth_cape_')
    arm=np.vectorize(lambda n:any(t in n.lower() for t in ('arm_upper','clavicle')))(rownames)
    torso=np.vectorize(lambda n:n.startswith('spine'))(rownames)
    other=np.where(~iscloth,weights,0).sum(axis=1)
    s=parsed[build][0]['m_modelSkeleton'];fe=parsed[build][1]['m_pFeModel']
    colliders={k:[r for r in fe.get(k,[]) if r.get('nCollisionMask',0) & (1 if build<56 else 8)] for k in ('m_TaperedCapsuleRigids','m_SphereRigids','m_BoxRigids')}
    for rs in colliders.values():
        for row in rs:
            row['control_name']=fe['m_CtrlName'][row['nNode']]
    summary[build]={'selected_long_cape_positions':len(selected),'source_cape_chains':chainrows,
        'native_bind_cape_controls_m':{n:(ws[n][:3,3]*.0254).tolist() for n in ws if re.fullmatch(r'iv_cloth_cape_\d+_\d+',n)},
        'native_parent':{n:parents.get(n) for n in ws if re.fullmatch(r'iv_cloth_cape_\d+_0',n)},
        'long_cape_vertices_with_arm_weights':int(np.any((weights>1e-6)&arm,axis=1)[selected].sum()),
        'long_cape_vertices_with_spine_weights':int(np.any((weights>1e-6)&torso,axis=1)[selected].sum()),
        'nonchain_influence_long_cape_min_median_max':list(map(float,(other[selected].min(),np.median(other[selected]),other[selected].max()))),
        'long_cape_arm_vertex_examples':[{'id':int(i),'source_height_m':float(points[i,2]),'weights':{str(n):float(w) for n,w in zip(rownames[i],weights[i]) if w>1e-6}} for i in selected if np.any(arm[i]&(weights[i]>1e-6))][:8],
        'physics_colliders':colliders,'FE_scalar_settings':{k:v for k,v in fe.items() if not isinstance(v,(dict,list))},
        'compiled_skeleton_bone_count':len(s['m_boneName']),
        'compiled_self_collision_layers':len(fe.get('m_SelfCollisionLayers',[])),
        'compiled_fabric_triangle_quad_counts':{k:len(fe.get(k,[])) for k in ('m_Tris','m_Quads','m_SimdTris','m_SimdQuads')}}

local=Path(r'C:\Users\catin\AppData\Local\dev.stormix.deadlock-mod-manager')
active=json.loads((local/'performance/active.json').read_text())
state=json.loads(Path(r'C:\Users\catin\AppData\Roaming\dev.stormix.deadlock-mod-manager/state.json').read_text(encoding='utf-8'))
config=json.loads(state['local-config'])['state']
gameinfo=(GAME/'citadel/gameinfo.gi').read_text()
backup=(GAME/'citadel/gameinfo.gi.bak').read_text()
pattern=r'^\s*"([^"\r\n]*(?:cloth|boneflex)[^"\r\n]*)"\s+"([^"\r\n]*)"'
current=dict(re.findall(pattern,gameinfo,re.M|re.I));before=dict(re.findall(pattern,backup,re.M|re.I))
overlay=GAME/'citadel/dmm_localization_default/pak01_dir.vpk';overlay_index=entries(overlay)
baseline=json.loads((OUT/'installation_and_packages.json').read_text())
idx=entries(Path(baseline['builds']['43']['vpk']))
overlaps=sorted(overlay_index.keys()&idx.keys())
settings={'performance_active':active,'performance_history':config.get('perfHistory'),
 'cloth_related_gameinfo':current,'cloth_related_backup_gameinfo':before,
 'overlay_resources':list(overlay_index),'overlay_overlap_with_invoker':overlaps,
 'gameinfo_search_paths_lines':[line.strip() for line in gameinfo.splitlines() if re.match(r'^\s*(Game|Mod|Write)\s+',line)],
 'backup_gameinfo_sha256':sha(backup.encode()),'active_gameinfo_sha256':sha(gameinfo.encode())}
(OUT/'rig_and_environment.json').write_text(json.dumps({'rigs':summary,'environment':settings},indent=2))
print(json.dumps({'rig_summary':{v:{k:row[k] for k in ('selected_long_cape_positions','long_cape_vertices_with_arm_weights','long_cape_vertices_with_spine_weights','nonchain_influence_long_cape_min_median_max','native_bind_cape_controls_m','native_parent')} for v,row in summary.items()},'environment':settings},indent=2))
