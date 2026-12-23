"""Verify the garment edit scope, coupled layers, sturdy belt and retained FE."""
import json,hashlib,collections
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from outfit91_common import *
from kv3_resource_writer import blocks

def paint(g,p,i):return {g.nodes[p['joints'][int(j)]]['name']:float(w) for j,w in zip(p['ids'][i],p['weights'][i]) if w>1e-7}
def diff(a,b):return sum(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b))
def key(face):return min(tuple(face[k:])+tuple(face[:k]) for k in range(3))
def eq(a,b):return np.array_equal(np.asarray(a),np.asarray(b))
def normal(g,p):
    for m in g.g['meshes']:
        for q in m['primitives']:
            if g.acc(q['attributes']['POSITION']) is p['positions'] and g.g['materials'][q['material']]['name']==p['material']:return g.acc(q['attributes']['NORMAL'])
    raise AssertionError('normal primitive missing')

ctx=Context();old,p=loadplan(92),loadplan(93);author=json.loads((ROOT/'reports/build93/authoring.json').read_text());stage=json.loads((ROOT/'reports/v93_staging.json').read_text());da,db=[dm.load(str(Path(x['content'])/x['hero_dmx'])) for x in (old,p)];a,b=data(da,mesh(da,'Invoker_Body')),data(db,mesh(db,'Invoker_Body'));n=len(a['positions']);edited=set(author['body_changed_position_ids'])|set(author['body_changed_paint_ids']);fray=set(author['fray_source_ids']);oldref=pose(a['positions'],a['rows'],ctx.ref);allowed=set(np.flatnonzero((ctx.source_labels==0)&(oldref[:,2]<.55)))|set(author['white_source_ids'])|fray;assert edited<=allowed,(edited-allowed)
outside=np.array([i not in edited for i in range(n)]);assert np.max(abs(a['positions'][outside]-b['positions'][:n][outside]))<1e-7
for i in np.flatnonzero(outside):assert a['rows'][i]==b['rows'][i],int(i)
for m in [e for e in da.elements if e.type=='DmeMesh']:
    other=mesh(db,m.name)
    if m.name!='Invoker_Body':
        for k in m['currentState']:assert eq(m['currentState'][k],other['currentState'][k]),(m.name,k)
        assert eq(data(da,m)['faces'],data(db,other)['faces'])
    assert len(m.get('deltaStates',[]))==len(other.get('deltaStates',[]))
    for x,y in zip(m.get('deltaStates',[]),other.get('deltaStates',[])):
        assert list(x)==list(y)
        for k in x:assert eq(x[k],y[k]),(m.name,k)
for rel in [p['hero_model'],*[f'models/invoker_rem/personacape60/proxy_{i}.dmx' for i in (0,4,5,8)]]:assert (Path(old['content'])/rel).read_bytes()==(Path(p['content'])/rel).read_bytes()
for x,y in author['white_lining_pairs']:assert eq(b['faces'][x][::-1],b['faces'][y])
assert author['white_boundary_edges']==32 and author['white_visible_extension_m']==.010
model=p['hero_model']+'_c';assert dict(blocks((ROOT/p['base']/model).read_bytes())[1])[b'PHYS']==dict(blocks((ROOT/p['payload']/model).read_bytes())[1])[b'PHYS']
for path,h in author['protected_archives'].items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h

ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{x}_garments.gltf') for x in (92,93)];maps=[];partrows=[]
for index,(x,y) in enumerate(zip(ga.primitives,gb.primitives)):
    if index>=9:continue # band/medallion/ends intentionally transported
    mask=np.zeros(len(x['positions']),bool);mask[x['used']]=True
    if index==0:
        native=(ctx.frame@np.c_[x['positions'],np.ones(len(x['positions']))].T).T[:,:3];tree=cKDTree(a['positions']);dist,ids=tree.query(native);assert dist.max()<5e-6;mask&=np.array([int(i) not in edited and int(i) not in author['white_source_ids'] for i in ids])
    aa=collections.defaultdict(list);bb=collections.defaultdict(list)
    for i in np.flatnonzero(mask):aa[tuple(x['uv'][i])].append(int(i))
    for j in y['used']:bb[tuple(y['uv'][j])].append(int(j))
    f=np.full(len(x['positions']),-1,int);reverse={};err=0.;nx,ny=normal(ga,x),normal(gb,y)
    for uv,ii in aa.items():
        assert uv in bb,(index,uv);jj=bb[uv];assert len(ii)<=len(jj);cost=np.linalg.norm(x['positions'][ii,None]-y['positions'][None,jj],axis=2);pa=[paint(ga,x,i) for i in ii];pb=[paint(gb,y,j) for j in jj];cost+=.05*np.array([[diff(u,v) for v in pb] for u in pa]);cost+=.001*np.linalg.norm(nx[ii,None]-ny[None,jj],axis=2);rr,cc=linear_sum_assignment(cost)
        for r,c in zip(rr,cc):
            i,j=ii[r],jj[c];assert diff(pa[r],pb[c])<1e-6,(index,i);f[i]=j;reverse[j]=i;err=max(err,float(np.linalg.norm(x['positions'][i]-y['positions'][j])))
    assert err<5e-6,(index,err)
    # The compiler may split/merge equivalent normal or morph buffer aliases
    # when a mesh gains faces. Compare actual corner attributes, not indices.
    canonical={}
    for uv,ii in aa.items():
        for i in ii:
            same=[k for k in ii if np.linalg.norm(x['positions'][i]-x['positions'][k])<5e-6 and diff(paint(ga,x,i),paint(ga,x,k))<1e-6 and np.linalg.norm(nx[i]-nx[k])<.001];canonical[i]=min(same)
        for j in bb[uv]:
            match=[i for i in ii if np.linalg.norm(x['positions'][i]-y['positions'][j])<5e-6 and diff(paint(ga,x,i),paint(gb,y,j))<1e-6 and np.linalg.norm(nx[i]-ny[j])<.001]
            if match:reverse[j]=canonical[min(match)]
    oldfaces=x['faces'][mask[x['faces']].all(1)];expected=collections.Counter(key([canonical[i] for i in face]) for face in oldfaces.tolist());actual=collections.Counter(key([reverse[j] for j in face]) for face in y['faces'].tolist() if all(j in reverse for j in face));assert expected==actual,(index,'protected faces',len(expected),len(actual))
    maps.append((x,y,f,mask));partrows.append({'material':x['material'],'protected_vertices':int(mask.sum()),'max_bind_error_m':err})

# Check actual compiled lining pairs and their named byte skin weights.
part=gb.primitives[0];native=(ctx.frame@np.c_[part['positions'],np.ones(len(part['positions']))].T).T[:,:3];tree=cKDTree(native);groups=collections.defaultdict(list)
def geom(points):return tuple(sorted(tuple(np.round(v,6)) for v in points))
for i,face in enumerate(part['faces']):groups[geom(native[face])].append(i)
pairvertices=[]
for blue,white in author['white_lining_pairs']:
    dist,ii=tree.query(b['positions'][b['faces'][blue]]);assert dist.max()<5e-6;faces=groups[geom(native[ii])];assert len(faces)>=2;f1,f2=part['faces'][faces[:2]];normal1=np.cross(native[f1[1]]-native[f1[0]],native[f1[2]]-native[f1[0]]);normal2=np.cross(native[f2[1]]-native[f2[0]],native[f2[2]]-native[f2[0]]);assert normal1@normal2<0
    for i in f1:
        j=int(f2[np.linalg.norm(native[f2]-native[i],axis=1).argmin()]);assert eq(part['positions'][i],part['positions'][j]);assert diff(paint(gb,part,int(i)),paint(gb,part,j))==0;pairvertices.append((int(i),j))

bd=dm.load(str(Path(p['content'])/p['belt_dmx']));band=data(bd,mesh(bd,'Leather_Belt50'));bandref=pose(band['positions'],band['rows'],ctx.ref).reshape(64,8,3);assert max(diff(r,{'pelvis':.4,'spine_0':.6}) for r in band['rows'])<1e-6
assert np.max(abs(np.linalg.norm(bandref[:,3]-bandref[:,0],axis=1)-.006))<1e-6;assert np.max(abs(np.linalg.norm(bandref[:,4]-bandref[:,7],axis=1)-.006))<1e-6
for mn in ('Leather_Belt50','Hanging_Leather_Ends51'):
    q=data(bd,mesh(bd,mn));edges=collections.Counter(tuple(sorted((int(u),int(v)))) for face in q['faces'] for u,v in zip(face,np.roll(face,1)));assert all(v==2 for v in edges.values()),mn
mat=next(m for m in gb.g['materials'] if m['name']=='leather');assert 'garments93/leather_normal' in mat['extras']['vmat']['TextureParams']['g_tNormalRoughness']
pose_error=0.;pair_error=0.;finite=0
for sample in ctx.bank:
    wa=constrained_worlds(ga,sample['clip'],sample['time']);wb=constrained_worlds(gb,sample['clip'],sample['time'])
    for x,y,f,mask in maps:
        v=gb.pose(y,wb);assert np.isfinite(v).all();pose_error=max(pose_error,float(np.linalg.norm(ga.pose(x,wa)[mask]-v[f[mask]],axis=1).max()))
    v=gb.pose(part,wb);indices=np.array(pairvertices);pair_error=max(pair_error,float(np.linalg.norm(v[indices[:,0]]-v[indices[:,1]],axis=1).max()))
    for x in gb.primitives:assert np.isfinite(gb.pose(x,wb)).all();finite+=1
assert pose_error<5e-6 and pair_error<1e-7,(pose_error,pair_error)
def targets(g,p):
    for mesh_ in g.g['meshes']:
        for primitive in mesh_['primitives']:
            if g.acc(primitive['attributes']['POSITION']) is p['positions'] and g.g['materials'][primitive['material']]['name']==p['material']:return primitive.get('targets',[])
    raise AssertionError('missing morph primitive')
me=0.;mc=0
for x,y,f,mask in maps:
    oldt,newt=targets(ga,x),targets(gb,y);assert len(oldt)==len(newt)
    for u,v in zip(oldt,newt):
        assert u.keys()==v.keys()
        for k in u:me=max(me,float(abs(ga.acc(u[k])[mask]-gb.acc(v[k])[f[mask]]).max()));mc+=1
assert me<2e-4,me
manifest=json.loads((ROOT/'assets/compiled_review/v92_cape_editor.json').read_text());cape=ga.primitives[5];newcape=gb.primitives[5];f=next(f for x,y,f,mask in maps if x is cape);parts={}
for label,info in manifest['parts'].items():
    vertices=set(f[np.unique(cape['faces'][info['triangle_indices']])].tolist());indices=[i for i,face in enumerate(newcape['faces']) if all(int(v) in vertices for v in face)];assert len(indices)==len(info['triangle_indices']);parts[label]={'triangle_indices':indices}
manifest.update(build=93,model_sha256=stage['payload_hashes'][model],parts=parts,position_count=len(newcape['positions']),index_count=len(newcape['faces'])*3);(ROOT/'assets/compiled_review/v93_cape_editor.json').write_text(json.dumps(manifest,indent=2))
audit={**stage,'source_edits_limited_to_shirt_layers_and_belt':True,'compiled_protected_parts':partrows,'skeletal_pose_samples':len(ctx.bank),'protected_surface_max_pose_error_m':pose_error,'white_lining_paired_vertices':len(pairvertices),'white_lining_pair_max_pose_error_m':pair_error,'white_follows_blue_instead_of_independent_leg_panels':True,'band_thickness_m':.006,'band_has_uniform_skin_and_smooth_profile':True,'band_closed_manifold':True,'folded_belt_closed_manifold':True,'leather_wrinkle_normal_removed':True,'all_facial_morphs_preserved':True,'morph_attribute_checks':mc,'decoded_morph_max_error':me,'old_triangles':sum(len(q['faces']) for q in ga.primitives),'new_triangles':sum(len(q['faces']) for q in gb.primitives),'old_material_draw_parts':len(ga.primitives),'new_material_draw_parts':len(gb.primitives),'new_solver_controls_or_guards':0,'native_cloth_executed':False,'collision_limit':'Baked geometry/skin fitting; not a promise of collision-free contact in every native animation, per user choice to retain the solver.'};(ROOT/'reports/v93_content_audit.json').write_text(json.dumps(audit,indent=2));print('AUDIT93 PASS',len(ctx.bank),'poses; protected error m',pose_error,'white pair m',pair_error,'morph error',me)
