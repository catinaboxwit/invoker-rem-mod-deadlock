"""Validate baked source/compiled fit and preserve accepted88 rendering/physics."""
import copy,json,collections
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import linear_sum_assignment
from runtime_common import ROOT
from cloth_pose46 import Gltf
from measure_rear_clearance76 import prepare,rear_depth
from cape_support75 import constrained_worlds
from lower_back_fit89 import weight
from kv3_resource_writer import blocks
from v23_native import dm

stage=json.loads((ROOT/'reports/v89_staging.json').read_text());author=json.loads((ROOT/'reports/build89/authoring.json').read_text());plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (88,89)}
source_records=[];source_fits={}
for r in author['meshes']:
    key=r['source_key'];docs={v:dm.load(str(Path(p['content'])/p[key])) for v,p in plans.items()};a={m.name:m for m in docs[88].elements if m.type=='DmeMesh'};b={m.name:m for m in docs[89].elements if m.type=='DmeMesh'}
    for name,x in a.items():
        y=b[name]
        for field in x['currentState']:
            if name==r['mesh'] and field in ('position$0','normal$0'):continue
            assert np.array_equal(np.asarray(x['currentState'][field]),np.asarray(y['currentState'][field])),(name,field)
        for fs,gs in zip(x['faceSets'],y['faceSets']):assert list(fs['faces'])==list(gs['faces'])
        for ds,es in zip(x.get('deltaStates',[]),y.get('deltaStates',[])):
            assert ds.name==es.name
            for field in ds:assert np.array_equal(np.asarray(ds[field]),np.asarray(es[field])),(name,ds.name,field)
        if name!=r['mesh']:assert np.array_equal(np.asarray(x['currentState']['position$0']),np.asarray(y['currentState']['position$0'])),name
    x,y=a[r['mesh']],b[r['mesh']];old=np.array(x['currentState']['position$0']);new=np.array(y['currentState']['position$0']);changed=np.flatnonzero(np.linalg.norm(new-old,axis=1)>1e-7);assert set(changed)==set(r['source_vertex_ids'])
    M=np.array(r['body_mesh_to_model']);delta=(M[:3,:3]@(new-old).T).T*.0254;assert abs(delta[:,1:]).max()<1e-7 and delta[:,0].min()>-1e-7 and delta[:,0].max()<.045001
    oldnative=(M@np.c_[old,np.ones(len(old))].T).T[:,:3]*.0254
    source_fits[key]=(oldnative,delta)
    pi=np.array(x['currentState']['position$0Indices']);tri=[]
    for fs in x['faceSets']:
        face=[]
        for corner in fs['faces']:
            if corner>=0:face.append(corner);continue
            for i in range(1,len(face)-1):tri.append(pi[[face[0],face[i],face[i+1]]])
            face=[]
    t0,t1=old[np.array(tri)],new[np.array(tri)];n0=np.cross(t0[:,1]-t0[:,0],t0[:,2]-t0[:,0]);n1=np.cross(t1[:,1]-t1[:,0],t1[:,2]-t1[:,0]);assert (np.linalg.norm(n1,axis=1)>1e-8).all() and ((n0*n1).sum(1)>0).all()
    normals=np.flatnonzero(np.linalg.norm(np.array(x['currentState']['normal$0'])-np.array(y['currentState']['normal$0']),axis=1)>1e-8)
    for ds in x.get('deltaStates',[]):assert not set(normals)&set(ds.get('normal$0Indices',[]))
    source_records.append({'mesh':r['mesh'],'changed_source_vertices':len(changed),'triangles':len(tri),'flipped_or_degenerate_triangles':0,'facial_morph_position_and_normal_deltas_unchanged':True})
for rel in (plans[88]['hero_model'],'models/invoker_rem/personacape60/proxy_0.dmx','models/invoker_rem/personacape60/proxy_4.dmx','models/invoker_rem/personacape60/proxy_5.dmx','models/invoker_rem/personacape60/proxy_8.dmx'):
    assert (Path(plans[88]['content'])/rel).read_bytes()==(Path(plans[89]['content'])/rel).read_bytes(),rel

ga,body,cape,faces,regions,frame=prepare(88);gb=Gltf(ROOT/'assets/compiled_review/v89_garments.gltf')
def expanded(x,y):
    old=collections.defaultdict(list);new=collections.defaultdict(list)
    for i,uv in enumerate(x['uv']):old[tuple(uv)].append(i)
    for i,uv in enumerate(y['uv']):new[tuple(uv)].append(i)
    assert old.keys()==new.keys();forward=np.zeros(len(x['positions']),int);reverse=np.zeros(len(y['positions']),int)
    for uv,ii in old.items():
        jj=new[uv];assert len(ii)==len(jj);cost=np.linalg.norm(x['positions'][ii,None]-y['positions'][None,jj],axis=2)
        # Coincident book-page vertices can have identical UV/positions but
        # different leaf bones. Include paint when disambiguating those copies.
        pa=[paint(ga,x,i) for i in ii];pb=[paint(gb,y,j) for j in jj]
        cost+=np.array([[0. if a==b else 1. for b in pb] for a in pa])
        rows,cols=linear_sum_assignment(cost)
        for row,col in zip(rows,cols):forward[ii[row]]=jj[col];reverse[jj[col]]=ii[row]
    error=float(np.linalg.norm(x['positions'][reverse]-y['positions'],axis=1).max());assert error<5e-6,(x['material'],len(x['faces']),error,int(np.linalg.norm(x['positions'][reverse]-y['positions'],axis=1).argmax()))
    def signature(p):
        return collections.Counter(min(tuple(tuple(p['uv'][j]) for j in f[k:])+tuple(tuple(p['uv'][j]) for j in f[:k]) for k in range(3)) for f in p['faces'])
    assert signature(x)==signature(y)
    return forward,reverse,error
def paint(g,p,i):return sorted((g.nodes[p['joints'][int(j)]]['name'],round(float(w),6)) for j,w in zip(p['ids'][i],p['weights'][i]) if w>1e-7)
maps=[];partrows=[]
for x in ga.primitives:
    y=next(y for y in gb.primitives if y['material']==x['material'] and len(y['faces'])==len(x['faces']));expected=copy.copy(x);native=(frame@np.c_[x['positions'],np.ones(len(x['positions']))].T).T[:,:3]
    if x['material']=='invoker_kid_body' or (x['material']=='invoker_kid_cape' and len(x['faces'])==360):
        # Compiled skin weights are quantized to 8 bits, while the authored
        # support fade uses original float weights. Verify actual source deltas
        # rather than incorrectly recomputing the fade from rounded paint.
        # Belt materials share a position buffer; even the buckle primitive
        # therefore exposes unused leather vertices in its attribute array.
        src,delta=source_fits['hero_dmx' if len(x['faces'])>1000 else 'belt_dmx'];selected=np.flatnonzero(weight(native)>0);distance,indices=cKDTree(src).query(native[selected]);assert distance.max()<5e-6
        target=native.copy();target[selected]+=delta[indices];expected['positions']=(np.linalg.inv(frame)@np.c_[target,np.ones(len(target))].T).T[:,:3]
    f,r,err=expanded(expected,y);outside=np.linalg.norm(expected['positions']-x['positions'],axis=1)<1e-7
    for j,i in enumerate(r):assert paint(ga,x,int(i))==paint(gb,y,j),(x['material'],j)
    maps.append((x,y,f,r,outside));partrows.append({'material':x['material'],'old_vertices':len(x['positions']),'new_vertices':len(y['positions']),'triangles':len(x['faces']),'expected_position_error_m':err})
    assert len(x['positions'])==len(y['positions'])
pose_error=0.;pose_count=0
for clip in gb.anim:
    end=max(float(gb.acc(s['input'])[-1,0]) for s in gb.anim[clip]['samplers'])
    for time in np.linspace(0,end,3):
        wa,wb=constrained_worlds(ga,clip,time),constrained_worlds(gb,clip,time)
        for x,y,f,r,outside in maps:
            a,b=ga.pose(x,wa),gb.pose(y,wb)[f];assert np.isfinite(b).all();pose_error=max(pose_error,float(np.linalg.norm(a[outside]-b[outside],axis=1).max()))
        pose_count+=1
assert pose_error<5e-6,pose_error
def morphs(g,part):
    for mesh in g.g['meshes']:
        for p in mesh['primitives']:
            if g.acc(p['attributes']['POSITION']) is part['positions'] and g.g['materials'][p['material']]['name']==part['material']:return p.get('targets',[])
    raise AssertionError('morph primitive missing')
morph_error=0.;morph_checks=0
for x,y,f,r,outside in maps:
    a,b=morphs(ga,x),morphs(gb,y);assert len(a)==len(b)
    for da,db in zip(a,b):
        assert da.keys()==db.keys()
        for k in da:morph_error=max(morph_error,float(abs(ga.acc(da[k])[r]-gb.acc(db[k])).max()));morph_checks+=1
assert morph_error<2e-4,morph_error
assert dict(blocks((ROOT/plans[89]['payload']/(plans[89]['hero_model']+'_c')).read_bytes())[1])[b'PHYS']==dict(blocks((ROOT/plans[88]['payload']/(plans[88]['hero_model']+'_c')).read_bytes())[1])[b'PHYS']
manifest=json.loads((ROOT/'assets/compiled_review/v88_cape_editor.json').read_text());capemap=next(f for x,y,f,r,o in maps if x is cape);newcape=next(y for x,y,f,r,o in maps if x is cape)
newparts={}
for label,ids in regions.items():
    if label not in ('short','long'):continue
    verts=set(capemap[np.unique(cape['faces'][ids])].tolist());selection=[i for i,face in enumerate(newcape['faces']) if all(int(v) in verts for v in face)];assert len(selection)==len(ids);newparts[label]={'triangle_indices':selection}
manifest.update(build=89,model_sha256=stage['payload_hashes'][plans[89]['hero_model']+'_c'],parts=newparts,position_count=len(newcape['positions']),index_count=len(newcape['faces'])*3);(ROOT/'assets/compiled_review/v89_cape_editor.json').write_text(json.dumps(manifest,indent=2))
audit={**stage,'source_mesh_audit':source_records,'compiled_parts':partrows,'all_topology_uvs_and_skin_weights_unchanged':True,'no_added_vertices_or_triangles':True,'all_source_and_decoded_facial_morphs_preserved':True,'morph_attribute_checks':morph_checks,'decoded_morph_max_error':morph_error,'skeletal_pose_samples':pose_count,'protected_surface_max_error_m':pose_error,'cape_geometry_and_weights_unchanged':True,'new_simulation_work':0,'native_game_tested':False}
(ROOT/'reports/v89_content_audit.json').write_text(json.dumps(audit,indent=2));print('AUDIT89 PASS:',pose_count,'skeletal poses; protected error',pose_error,'morph error',morph_error,'no added vertices/triangles; PHYS byte exact88')
