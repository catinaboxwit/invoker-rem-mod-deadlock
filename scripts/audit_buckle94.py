"""Verify fixed buckle mounting, local tuck, compiled motion and exact93 scope."""
import json,hashlib,collections,copy
import numpy as np
from outfit91_common import *
from buckle94_common import crossings
from kv3_resource_writer import blocks

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def paint(g,p,i):return {g.nodes[p['joints'][int(j)]]['name']:float(w) for j,w in zip(p['ids'][i],p['weights'][i]) if w>1e-7}
def pdiff(a,b):return sum(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b))
def normals_(g,p):
    for m in g.g['meshes']:
        for q in m['primitives']:
            if g.acc(q['attributes']['POSITION']) is p['positions'] and g.g['materials'][q['material']]['name']==p['material']:return g.acc(q['attributes']['NORMAL'])
    raise AssertionError('missing primitive')
def targets(g,p):
    for m in g.g['meshes']:
        for q in m['primitives']:
            if g.acc(q['attributes']['POSITION']) is p['positions'] and g.g['materials'][q['material']]['name']==p['material']:return q.get('targets',[])
    raise AssertionError('missing primitive')

ctx=Context();old,p=loadplan(93),loadplan(94);author=json.loads((ROOT/'reports/build94/authoring.json').read_text());stage=json.loads((ROOT/'reports/v94_staging.json').read_text());ca,cb=Path(old['content']),Path(p['content']);assert (ca/p['hero_dmx']).read_bytes()==(cb/p['hero_dmx']).read_bytes()
source_changed=[]
for f in cb.rglob('*'):
    if f.is_file() and (ca/f.relative_to(cb)).exists() and f.read_bytes()!=(ca/f.relative_to(cb)).read_bytes():source_changed.append(f.relative_to(cb).as_posix())
assert source_changed==[p['belt_dmx']],source_changed
da,db=[dm.load(str(c/p['belt_dmx'])) for c in (ca,cb)];a,b={},{}
for m in [e for e in da.elements if e.type=='DmeMesh']:
    name=m.name;a[name]=data(da,m);b[name]=data(db,mesh(db,name));assert np.array_equal(a[name]['faces'],b[name]['faces']);assert np.array_equal(a[name]['uv'],b[name]['uv'])
    if name not in ('Gold_Buckle50','Hanging_Leather_Ends51'):
        for k in m['currentState']:assert np.array_equal(np.asarray(m['currentState'][k]),np.asarray(mesh(db,name)['currentState'][k])),(name,k)
ag,bg=a['Gold_Buckle50'],b['Gold_Buckle50'];ae,be=a['Hanging_Leather_Ends51'],b['Hanging_Leather_Ends51'];gp=pose(bg['positions'],bg['rows'],ctx.ref);ogp=pose(ag['positions'],ag['rows'],ctx.ref);ep=pose(be['positions'],be['rows'],ctx.ref);oep=pose(ae['positions'],ae['rows'],ctx.ref);rim=author['buckle_rim_vertex_ids'];assert np.max(abs(gp[:,1:]-ogp[:,1:]))<1e-7;assert np.max(abs(gp[rim]-ogp[rim]))<1e-7;assert bg['rows']==ag['rows'];assert np.max(abs(gp-np.array(author['buckle_reference_positions'])))<1e-7
assert np.max(abs(ep-np.array(author['folded_end_reference_positions'])))<1e-7;assert np.max(abs(ep[:,1:]-oep[:,1:]))<1e-7;N=len(ep)//2;assert np.max(abs((ep[:N]-ep[N:])-(oep[:N]-oep[N:])))<1e-7
locked=set(author['folded_end_locked_vertices']);assert all(pdiff(be['rows'][i],{'pelvis':.4,'spine_0':.6})<1e-6 for i in locked)
for i,r in enumerate(author['folded_end_final_rows']):assert pdiff(be['rows'][i],r)<1e-6
assert len(crossings(gp,bg['faces'],ep,be['faces']))==0
for path,h in author['protected_archives'].items():assert sha(Path(path))==h
assert stage['changed_resources']==[p['hero_model']+'_c'] and stage['added_resources']==[],stage
assert dict(blocks((ROOT/p['base']/(p['hero_model']+'_c')).read_bytes())[1])[b'PHYS']==dict(blocks((ROOT/p['payload']/(p['hero_model']+'_c')).read_bytes())[1])[b'PHYS']

ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{i}_garments.gltf') for i in (93,94)];assert len(ga.primitives)==len(gb.primitives)==12;protected=[];morph_checks=0;morph_error=0.
for index,(x,y) in enumerate(zip(ga.primitives,gb.primitives)):
    assert x['material']==y['material']
    if index in (10,11):continue # changed normals can split/reorder render aliases
    assert np.array_equal(x['faces'],y['faces']),(index,'topology');assert np.array_equal(x['uv'][x['used']],y['uv'][y['used']]),(index,'UV')
    used=x['used'];assert np.array_equal(used,y['used']),(index,'vertex indices');assert np.array_equal(x['positions'][used],y['positions'][used]),(index,'positions');assert np.array_equal(normals_(ga,x)[used],normals_(gb,y)[used]),(index,'normals')
    for i in used:assert pdiff(paint(ga,x,int(i)),paint(gb,y,int(i)))<1e-6
    protected.append((x,y));tx,ty=targets(ga,x),targets(gb,y);assert len(tx)==len(ty)
    for u,v in zip(tx,ty):
        assert u.keys()==v.keys()
        for k in u:morph_checks+=1;morph_error=max(morph_error,float(abs(ga.acc(u[k])[used]-gb.acc(v[k])[used]).max()))
assert morph_error<1e-7
goldpart,endpart=gb.primitives[10:12]
for q,part in ((bg,goldpart),(be,endpart)):
    native=(ctx.frame@np.c_[part['positions'],np.ones(len(part['positions']))].T).T[:,:3];dist,ii=cKDTree(q['positions']).query(native[part['used']]);assert dist.max()<5e-6
    for j,i in zip(part['used'],ii):assert pdiff(q['rows'][int(i)],paint(gb,part,int(j)))<1e-6
    tree=cKDTree(q['positions']);canonical=[min(tree.query_ball_point(v,5e-6)) for v in q['positions']];mapping={int(j):canonical[int(i)] for j,i in zip(part['used'],ii)}
    def key(f):return min(tuple(f[k:])+tuple(f[:k]) for k in range(3))
    assert collections.Counter(key([canonical[int(i)] for i in face]) for face in q['faces'])==collections.Counter(key([mapping[int(i)] for i in face]) for face in part['faces']),('compiled authored topology',part['material'])
pose_error=0.;contact_samples=[]
for sample in ctx.bank:
    wa=constrained_worlds(ga,sample['clip'],sample['time']);wb=constrained_worlds(gb,sample['clip'],sample['time'])
    for x,y in protected:pose_error=max(pose_error,float(np.linalg.norm(ga.pose(x,wa)[x['used']]-gb.pose(y,wb)[y['used']],axis=1).max()))
    gp=gb.pose(goldpart,wb);ep=gb.pose(endpart,wb);assert np.isfinite(gp).all() and np.isfinite(ep).all();hits=crossings(gp,goldpart['faces'],ep,endpart['faces']);contact_samples.append({'clip':sample['clip'],'time':sample['time'],'buckle_leather_intersections':len(hits)});assert not hits,(sample['clip'],sample['time'],hits)
assert pose_error<1e-7
manifest=json.loads((ROOT/'assets/compiled_review/v93_cape_editor.json').read_text());manifest.update(build=94,model_sha256=stage['payload_hashes'][p['hero_model']+'_c']);(ROOT/'assets/compiled_review/v94_cape_editor.json').write_text(json.dumps(manifest,indent=2))
report={**stage,'only_buckle_and_folded_ends_source_edits':True,'hero_source_byte_exact93':True,'buckle_rim_and_placement_preserved':True,'original_dome_depth_m':author['original_dome_depth_m'],'gold_material_byte_exact93':True,'folded_ends_topology_uv_pair_thickness_preserved':True,'folded_end_locked_vertices':len(locked),'skeletal_pose_samples':len(ctx.bank),'compiled_buckle_leather_intersections':sum(s['buckle_leather_intersections'] for s in contact_samples),'contact_samples':contact_samples,'protected_surface_max_pose_error_m':pose_error,'all_facial_morphs_preserved':True,'morph_attribute_checks':morph_checks,'decoded_morph_max_error':morph_error,'old_triangles':sum(len(q['faces']) for q in ga.primitives),'new_triangles':sum(len(q['faces']) for q in gb.primitives),'no_added_simulation_work':True,'native_game_executed':False}
(ROOT/'reports/v94_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT94 PASS',len(ctx.bank),'compiled poses, zero buckle/leather crossings; rim held; protected error',pose_error,flush=True)
