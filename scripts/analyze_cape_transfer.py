"""Map original garment components, proxy topology and output bindings to the port."""
import collections,json,re
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from cloth_pose46 import Gltf
from runtime_common import ROOT,parse_kv3,walk
OUT=ROOT/'reports/cape_transfer'

def source_elements(fe):
    a=fe.get('m_SourceElems',[])
    if not a:return []
    assert len(a)==4+sum((i+1)*n for i,n in enumerate(a[:4]))
    rows=[];at=4
    for arity,count in enumerate(a[:4],1):
        for _ in range(count):rows.append(a[at:at+arity]);at+=arity
    return rows

def proxy_group(name):
    m=re.match(r'\$cloth_m(\d+)p',name)
    return 'proxy'+m[1] if m else 'bone:'+name

def stats(values):
    a=np.array(values,float)
    return {'min':float(a.min()),'median':float(np.median(a)),'max':float(a.max())} if len(a) else None

physics={};models={}
for label in ('dota_persona','rem_stock','port43','port59'):
    fe=json.loads((OUT/(label+'_PHYS.json')).read_text())['m_pFeModel'];data=json.loads((OUT/(label+'_DATA.json')).read_text());models[label]=data
    names=fe['m_CtrlName'];groups=collections.defaultdict(list)
    for i,n in enumerate(names):groups[proxy_group(n)].append(i)
    elems=source_elements(fe);rows={}
    target_sources=collections.defaultdict(set)
    for record in fe.get('m_ReverseOffsets',[]):target_sources[record['nBoneCtrl']].add(record['nTargetNode'])
    for record in fe.get('m_NodeBases',[]):
        target_sources[record['nNode']].update(record[k] for k in ('nNodeX0','nNodeX1','nNodeY0','nNodeY1'))
    begin=0
    for fit in fe.get('m_FitMatrices',[]):
        target_sources[fit['nNode']].update(r['nNode'] for r in fe['m_FitWeights'][begin:fit['nEnd']]);begin=fit['nEnd']
    offsets=collections.defaultdict(list)
    for r in fe.get('m_CtrlOffsets',[]):offsets[r['nCtrlChild']].append((r['nCtrlParent'],1.))
    for r in fe.get('m_CtrlSoftOffsets',[]):offsets[r['nCtrlChild']].append((r['nCtrlParent'],r['flAlpha']))
    for group,ids in groups.items():
        if not group.startswith('proxy'):continue
        selected=set(ids);dynamic=[i for i in ids if i>=fe['m_nStaticNodes']];integrators=[fe['m_NodeIntegrator'][i] for i in dynamic]
        faces=[f for f in elems if len(f)>=3 and set(f)<=selected]
        rows[group]={'nodes':len(ids),'static':len(ids)-len(dynamic),'dynamic':len(dynamic),'node_ids':ids,
            'source_triangles':sum(len(f)==3 for f in faces),'source_quads':sum(len(f)==4 for f in faces),
            'native_bounds':{'min':np.array(fe['m_InitPose'])[ids,:3].min(0).tolist(),'max':np.array(fe['m_InitPose'])[ids,:3].max(0).tolist()},
            'integrator_values':{k:sorted({r[k] for r in integrators}) for k in ('flPointDamping','flAnimationForceAttraction','flAnimationVertexAttraction','flGravity')},
            'dynamic_inverse_mass':stats([fe['m_NodeInvMasses'][i] for i in dynamic]),
            'goal_binding_bones':sorted({names[j] for i in ids for j,w in offsets[i] if not names[j].startswith('$')}),
            'driven_render_bones':sorted(names[j] for j,sources in target_sources.items() if sources&selected),
            'internal_rod_rows':sum(set(r['nNode'])<=selected for r in fe['m_Rods'])}
    cross=collections.Counter()
    for r in fe['m_Rods']:
        aa,bb=r['nNode'];ga,gb=proxy_group(names[aa]),proxy_group(names[bb])
        if ga!=gb:cross[tuple(sorted((ga,gb)))]+=1
    physics[label]={'proxy_groups':rows,'source_arity_counts':fe['m_SourceElems'][:4],
        'cross_group_rod_rows':[{'groups':list(k),'rows':v} for k,v in cross.items()],
        'first_position_driven_node':fe['m_nFirstPositionDrivenNode'],
        'self_collision_layers':len(fe.get('m_SelfCollisionLayers',[])),
        'capsules':[{**r,'bone':names[r['nNode']]} for r in fe['m_TaperedCapsuleRigids']],
        'world_collision_nodes':[names[i] for i in fe['m_WorldCollisionNodes']],
        'all_fit_matrix_bones':[names[r['nNode']] for r in fe['m_FitMatrices']],
        'all_reverse_offset_bones':[names[r['nBoneCtrl']] for r in fe['m_ReverseOffsets']]}

components={}
for label in ('dota_cape','dota_shoulder','dota_sleeves'):
    g=Gltf(OUT/(label+'.gltf'));p=g.primitives[0];pos=p['positions'];parent=list(range(len(pos)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(a,b):parent[find(int(b))]=find(int(a))
    for a,b in cKDTree(pos).query_pairs(1e-6):union(a,b)
    for a,b,c in p['faces']:union(a,b);union(b,c)
    grouped=collections.defaultdict(list)
    for i in p['used']:grouped[find(int(i))].append(int(i))
    cs=[]
    for ids in sorted(grouped.values(),key=lambda ids:-len(ids)):
        ids=np.array(ids);selection=np.zeros(len(pos),bool);selection[ids]=True;f=p['faces'][selection[p['faces']].all(1)]
        influence=collections.Counter();cloth=[];nonsim=[]
        for i in ids:
            row={g.nodes[p['joints'][int(j)]]['name']:float(w) for j,w in zip(p['ids'][i],p['weights'][i]) if w>1e-6}
            influence.update(row);cloth.append(sum(w for n,w in row.items() if n.startswith(('cape_','bow_rear_','tie_'))));nonsim.append(sum(w for n,w in row.items() if not n.startswith(('cape_','bow_rear_','tie_'))))
        normal=np.cross(pos[f[:,1]]-pos[f[:,0]],pos[f[:,2]]-pos[f[:,0]])
        cs.append({'component':len(cs),'vertices':len(ids),'triangles':len(f),'ids':ids.tolist(),
            'bounds_min_m':pos[ids].min(0).tolist(),'bounds_max_m':pos[ids].max(0).tolist(),'centroid_m':pos[ids].mean(0).tolist(),
            'weighted_bones':influence.most_common(),'cloth_weight':stats(cloth),'noncloth_weight':stats(nonsim)})
    components[label]={'vertices':len(pos),'triangles':len(p['faces']),'components':cs,'bone_names':[g.nodes[i]['name'] for i in p['joints']]}

portplan=json.loads((ROOT/'config/runtime_v59_plan.json').read_text());doc=parse_kv3((Path(portplan['content'])/portplan['hero_model']).read_text());cloth=[]
for n in walk(doc):
    if n.get('_class')=='ClothChain':cloth.append({'name':n['name'],'root_bone':n['root_bone'],'joints':n['chain']['joints']})
missing={}
for label in ('port43','port59','rem_stock'):
    names=set(models[label]['m_modelSkeleton']['m_boneName']);original=models['dota_persona']['m_modelSkeleton']['m_boneName']
    missing[label]={'original_dynamic_render_bones_present_exact_name':[n for n in original if n.startswith(('cape_','bow_rear_','tie_')) and n in names],
       'original_dynamic_render_bones_with_port_prefix':[n for n in original if n.startswith(('cape_','bow_rear_','tie_')) and 'iv_cloth_dota_'+n in names],
       'original_dynamic_render_bones_missing':[n for n in original if n.startswith(('cape_','bow_rear_','tie_')) and n not in names and 'iv_cloth_dota_'+n not in names]}
report={'physics':physics,'visible_parts':components,'port59_authored_cloth_chains':cloth,'original_bone_coverage':missing,
 'native_solver_executed':False,'component_connectivity_tolerance_m':1e-6}
(OUT/'cape_structure_analysis.json').write_text(json.dumps(report,indent=2))
for label,r in physics.items():
 print(label,'source elements',r['source_arity_counts'])
 for name,row in r['proxy_groups'].items():print(name,json.dumps({k:v for k,v in row.items() if k not in ('node_ids','native_bounds')}))
for label,r in components.items():
 print(label,'components',len(r['components']))
 for c in r['components']:print(c['component'],c['vertices'],c['triangles'],'center',np.round(c['centroid_m'],3).tolist(),'weights',c['weighted_bones'][:6],'cloth weight',c['cloth_weight'])
print('coverage',json.dumps(missing,indent=2))
