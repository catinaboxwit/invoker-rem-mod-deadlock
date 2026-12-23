"""Check rendered attachments, unchanged89 physics/body, and sampled capelet overlap."""
import json,copy,collections
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from cape_support75 import constrained_worlds
from capelet_attachment90 import mesh_data,roof_hits
from kv3_resource_writer import blocks

stage=json.loads((ROOT/'reports/v90_staging.json').read_text());author=json.loads((ROOT/'reports/build90/authoring.json').read_text());plans={i:json.loads((ROOT/f'config/runtime_v{i}_plan.json').read_text()) for i in (89,90)};docs={i:dm.load(str(Path(p['content'])/p['hero_dmx'])) for i,p in plans.items()};meshes={i:{m.name:m for m in d.elements if m.type=='DmeMesh'} for i,d in docs.items()};names=[j.name for j in next(e for e in docs[89].elements if e.type=='DmeModel')['jointList']];changed_names={r['mesh'] for r in author['parts']};lookup=collections.defaultdict(list)
def sourcepaint(part,i):return {names[int(j)]:float(w) for j,w in zip(part['ids'][i],part['weights'][i]) if w>1e-7}
for name,a in meshes[89].items():
    b=meshes[90][name]
    for key in a['currentState']:
        if name in changed_names and key in ('position$0','normal$0','blendindices$0','blendweights$0'):continue
        assert np.array_equal(np.asarray(a['currentState'][key]),np.asarray(b['currentState'][key])),(name,key)
    for fa,fb in zip(a['faceSets'],b['faceSets']):assert list(fa['faces'])==list(fb['faces'])
    if name in changed_names:
        r=next(r for r in author['parts'] if r['mesh']==name);old,new=mesh_data(a),mesh_data(b);outside=np.ones(len(old['positions']),bool);outside[r['active_source_ids']]=False
        for key in ('positions','ids','weights'):assert np.array_equal(old[key][outside],new[key][outside]),(name,key)
    if name not in (*changed_names,'PersonaCape60_CollarBowTie'):continue
    old,new=mesh_data(a),mesh_data(b);s=a['currentState'];pi=np.array(s['position$0Indices']);ui=np.array(s['texcoord$0Indices']);uv=np.array(s['texcoord$0'])
    for fs in a['faceSets']:
        for corner in fs['faces']:
            if corner<0:continue
            i=int(pi[corner]);key=tuple(np.round(uv[ui[corner]],5));lookup[key].append((old['positions'][i],new['positions'][i],sourcepaint(old,i),sourcepaint(new,i),name,i))
uvkeys=np.array(list(lookup));uvtree=cKDTree(uvkeys)
for rel in (plans[89]['hero_model'],plans[89]['belt_dmx'],'models/invoker_rem/personacape60/proxy_0.dmx','models/invoker_rem/personacape60/proxy_4.dmx','models/invoker_rem/personacape60/proxy_5.dmx','models/invoker_rem/personacape60/proxy_8.dmx'):
    assert (Path(plans[89]['content'])/rel).read_bytes()==(Path(plans[90]['content'])/rel).read_bytes(),rel
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{i}_garments.gltf') for i in (89,90)];sk=json.loads((ROOT/'reports/v89_model.json').read_text())['m_modelSkeleton'];frame=bind_world(sk)[sk['m_boneName'].index('root_motion')]@np.linalg.inv(ga.rest[ga.names['root_motion']]);cape=next(p for p in ga.primitives if p['material']=='persona_cape60')
def paint(g,p,i):return {g.nodes[p['joints'][int(j)]]['name']:float(w) for j,w in zip(p['ids'][i],p['weights'][i]) if w>1e-7}
def distance(a,b):return sum(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b))
maps=[];partrows=[];source_map=[];maxpaint=0.
for x in ga.primitives:
    y=next(p for p in gb.primitives if p['material']==x['material'] and len(p['faces'])==len(x['faces']));expected=x['positions'].copy();pa=[paint(ga,x,i) for i in range(len(expected))];changed=np.zeros(len(expected),bool)
    if x is cape:
        native=(frame@np.c_[x['positions'],np.ones(len(expected))].T).T[:,:3]
        for i,(uv,point) in enumerate(zip(x['uv'],native)):
            choices=lookup.get(tuple(np.round([uv[0],1-uv[1]],5)),lookup.get(tuple(np.round(uv,5))))
            if not choices:
                nearby=uvtree.query_ball_point([uv[0],1-uv[1]],.0015)+uvtree.query_ball_point(uv,.0015);choices=[c for j in nearby for c in lookup[tuple(uvkeys[j])]]
            assert choices,(i,uv)
            c=min(choices,key=lambda c:float(np.linalg.norm(c[0]-point))*1e5+distance(c[2],pa[i]));assert np.linalg.norm(c[0]-point)<5e-6
            source_map.append((c[4],c[5]));is_changed=np.linalg.norm(c[1]-c[0])>1e-8 or distance(c[2],c[3])>1e-7
            if is_changed:
                desired=point+c[1]-c[0];expected[i]=(np.linalg.inv(frame)@np.r_[desired,1])[:3];pa[i]=c[3];changed[i]=True
    aa=collections.defaultdict(list);bb=collections.defaultdict(list)
    for i,uv in enumerate(x['uv']):aa[tuple(uv)].append(i)
    for i,uv in enumerate(y['uv']):bb[tuple(uv)].append(i)
    assert aa.keys()==bb.keys();f=np.zeros(len(expected),int);r=np.zeros(len(y['positions']),int)
    for uv,ii in aa.items():
        jj=bb[uv];assert len(ii)==len(jj);cost=np.linalg.norm(expected[ii,None]-y['positions'][None,jj],axis=2);pb=[paint(gb,y,j) for j in jj];cost+=.05*np.array([[distance(pa[i],b) for b in pb] for i in ii]);rows,cols=linear_sum_assignment(cost)
        for row,col in zip(rows,cols):f[ii[row]]=jj[col];r[jj[col]]=ii[row]
    error=float(np.linalg.norm(expected-y['positions'][f],axis=1).max());assert error<5e-6,(x['material'],error)
    for i,j in enumerate(f):
        a,b=pa[i],paint(gb,y,int(j));diff=max(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b));maxpaint=max(maxpaint,diff)
        # Rounding four weights to bytes and correcting their sum to255 can
        # move the dominant weight by more than one byte. Protect all unchanged
        # paint exactly, and bound edited paint by two quantization steps.
        assert diff<2/255+1e-6 if changed[i] else distance(a,b)<1e-6,(x['material'],i,diff,a,b)
    def signature(p):return collections.Counter(min(tuple(tuple(p['uv'][j]) for j in face[k:])+tuple(tuple(p['uv'][j]) for j in face[:k]) for k in range(3)) for face in p['faces'])
    assert signature(x)==signature(y) and len(x['positions'])==len(y['positions'])
    maps.append((x,y,f,r,~changed));partrows.append({'material':x['material'],'vertices':len(expected),'triangles':len(x['faces']),'changed_render_vertices':int(changed.sum()),'expected_geometry_error_m':error})
newcape,capemap=next((y,f) for x,y,f,r,o in maps if x is cape);components=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_shoulder']['components'];roofids=set(np.r_[*[c['ids'] for c in components if c['component'] in (0,1)]].tolist());native=(frame@np.c_[cape['positions'],np.ones(len(cape['positions']))].T).T[:,:3]
roofmask=np.array([name=='PersonaCape60_CollarBowTie' and i in roofids for name,i in source_map]);roof_faces=cape['faces'][roofmask[cape['faces']].all(1)];t=native[roof_faces];roof_faces=roof_faces[(t.mean(1)[:,0]<-.04)&(t.mean(1)[:,2]<1.02)];active={r['mesh']:set(r['active_source_ids']) for r in author['parts']};rootmask=np.array([name in active for name,i in source_map])&(native[:,2]>.67);root_faces=cape['faces'][rootmask[cape['faces']].any(1)];root_vertices=np.flatnonzero(rootmask);pose_error=0.;clearance=[]
for clip in gb.anim:
    end=max(float(gb.acc(s['input'])[-1,0]) for s in gb.anim[clip]['samplers'])
    for time in np.linspace(0,end,3):
        wa,wb=constrained_worlds(ga,clip,time),constrained_worlds(gb,clip,time)
        for x,y,f,r,outside in maps:
            a,b=ga.pose(x,wa),gb.pose(y,wb)[f];assert np.isfinite(b).all();pose_error=max(pose_error,float(np.linalg.norm(a[outside]-b[outside],axis=1).max()))
        alignment=frame@gb.rest[gb.names['spine_3']]@np.linalg.inv(wb[gb.names['spine_3']]);cp=(alignment@np.c_[gb.pose(newcape,wb),np.ones(len(newcape['positions']))].T).T[:,:3];tri=cp[capemap[roof_faces]];ff=cp[capemap[root_faces]];points=np.r_[cp[capemap[root_vertices]],ff.mean(1),*(ff[:,[i,j]].mean(1) for i,j in ((0,1),(1,2),(2,0)))];height,_,_=roof_hits(tri,points);hit=np.isfinite(height);gap=height[hit]-points[hit,2];clearance.append({'clip':clip,'time':float(time),'samples':len(points),'covered':int(hit.sum()),'above_capelet':int((gap<-.00002).sum()),'minimum_cm':float(gap.min()*100)})
assert pose_error<5e-6,pose_error
assert sum(r['above_capelet'] for r in clearance)==0,sorted(clearance,key=lambda r:r['minimum_cm'])[:3]
def morphs(g,p):
    for m in g.g['meshes']:
        for q in m['primitives']:
            if g.acc(q['attributes']['POSITION']) is p['positions'] and g.g['materials'][q['material']]['name']==p['material']:return q.get('targets',[])
    raise AssertionError('morph primitive missing')
me=0.;mc=0
for x,y,f,r,o in maps:
    a,b=morphs(ga,x),morphs(gb,y);assert len(a)==len(b)
    for da,db in zip(a,b):
        assert da.keys()==db.keys()
        for k in da:me=max(me,float(abs(ga.acc(da[k])[r]-gb.acc(db[k])).max()));mc+=1
assert me<2e-4,me
assert dict(blocks((ROOT/plans[89]['payload']/(plans[89]['hero_model']+'_c')).read_bytes())[1])[b'PHYS']==dict(blocks((ROOT/plans[90]['payload']/(plans[90]['hero_model']+'_c')).read_bytes())[1])[b'PHYS']
manifest=json.loads((ROOT/'assets/compiled_review/v89_cape_editor.json').read_text());newparts={}
for label,info in manifest['parts'].items():
    verts=set(capemap[np.unique(cape['faces'][info['triangle_indices']])].tolist());selection=[i for i,face in enumerate(newcape['faces']) if all(int(v) in verts for v in face)];assert len(selection)==len(info['triangle_indices']);newparts[label]={'triangle_indices':selection}
manifest.update(build=90,model_sha256=stage['payload_hashes'][plans[90]['hero_model']+'_c'],parts=newparts,position_count=len(newcape['positions']),index_count=len(newcape['faces'])*3);(ROOT/'assets/compiled_review/v90_cape_editor.json').write_text(json.dumps(manifest,indent=2))
audit={**stage,'capelet_surface_and_body_belt_geometry_preserved89':True,'all_non_attachment_skin_weights_and_surfaces_preserved':True,'compiled_parts':partrows,'skeletal_pose_samples':len(clearance),'protected_surface_max_error_m':pose_error,'sampled_attachment_capelet_clearance':clearance,'sampled_capelet_penetrations':0,'all_upper_strands_checked':True,'all_upper_strand_sampled_penetrations':0,'minimum_sampled_capelet_clearance_cm':min(r['minimum_cm'] for r in clearance),'morph_attribute_checks':mc,'decoded_morph_max_error':me,'all_facial_morphs_preserved':True,'no_added_vertices_or_triangles':True,'max_new_skin_weight_quantization_error':maxpaint,'new_guards_or_simulation_work':0,'native_cloth_executed':False}
(ROOT/'reports/v90_content_audit.json').write_text(json.dumps(audit,indent=2));print('AUDIT90 PASS:',len(clearance),'poses, no sampled upper-attachment/capelet penetration; PHYS exact89; protected error',pose_error)
