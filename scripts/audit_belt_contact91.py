"""Check compiled belt vertices and their garment contact planes in 147 poses.

This checks authored attachment surfaces, not arbitrary whole-scene collision
or Deadlock cloth simulation. Open hems and moving limbs make infinite forward
ray envelopes unsuitable for fitting a waist accessory.
"""
from outfit91_common import *
from trimesh.triangles import points_to_barycentric
ctx=Context();p=loadplan(91);g=Gltf(ROOT/'assets/compiled_review/v91_garments.gltf');d=dm.load(str(Path(p['content'])/p['belt_dmx']));report=json.loads((ROOT/'reports/build91/belt_authoring.json').read_text());body=ctx.reference['body'];center=np.array(report['target_waist_center_reference_m'])
def rays(points,directions,tri):
    out=[];aa=tri[:,0];e1=tri[:,1]-aa;e2=tri[:,2]-aa
    for start in range(0,len(points),32):
        o=points[start:start+32];v=directions[start:start+32];h=np.cross(v[:,None],e2[None]);det=np.einsum('tj,ntj->nt',e1,h);good=abs(det)>1e-10;inv=np.divide(1.,det,out=np.zeros_like(det),where=good);s=o[:,None]-aa[None];u=np.einsum('ntj,ntj->nt',s,h)*inv;q=np.cross(s,e1[None]);w=np.einsum('nj,ntj->nt',v,q)*inv;t=np.einsum('tj,ntj->nt',e2,q)*inv;good&=(u>=-1e-6)&(w>=-1e-6)&(u+w<=1.000001)&(t>0)&(t<1.2);depth=np.where(good,t,-np.inf);ii=depth.argmax(1)
        for i,j in enumerate(ii):out.append((bool(np.isfinite(depth[i,j])),int(j),[1-float(u[i,j])-float(w[i,j]),float(u[i,j]),float(w[i,j])]))
    return out
parts={};geometry=[]
for mn,mat in (('Leather_Belt50','leather'),('Hanging_Leather_Ends51','persona_cape60'),('Gold_Buckle50','gold')):
    source=data(d,mesh(d,mn));q=next(x for x in g.primitives[9:] if x['material']==mat);native=(ctx.frame@np.c_[q['positions'],np.ones(len(q['positions']))].T).T[:,:3];tree=cKDTree(source['positions']);render_to_source={};source_to_render={};error=0.
    for i in q['used']:
        dist,near=tree.query(native[i]);assert dist<5e-6,(mn,i,dist);options=tree.query_ball_point(native[i],5e-6)
        row={g.nodes[q['joints'][int(j)]]['name']:float(w) for j,w in zip(q['ids'][i],q['weights'][i]) if w>1e-7}
        def diff(j):return sum(abs(source['rows'][j].get(n,0)-row.get(n,0)) for n in set(source['rows'][j])|set(row))
        si=min(options,key=diff);assert diff(si)<1e-6,(mn,i,diff(si));render_to_source[int(i)]=si;source_to_render[si]=int(i);error=max(error,float(dist))
    # Duplicate fans have the same skin and location; select any exact alias.
    for si in source['used']:
        if int(si) in source_to_render:continue
        candidates=[i for i,j in render_to_source.items() if np.linalg.norm(source['positions'][si]-source['positions'][j])<5e-6 and source['rows'][int(si)]==source['rows'][j]];assert candidates,(mn,int(si));source_to_render[int(si)]=candidates[0]
    reference=(ctx.frame@np.c_[g.pose(q,constrained_worlds(g,'weapon_stand_idle',0)),np.ones(len(q['positions']))].T).T[:,:3];parts[mn]=(source,q,source_to_render,reference);geometry.append({'mesh':mn,'used_render_vertices':len(q['used']),'triangles':len(q['faces']),'max_expected_position_error_m':error,'skin_weights_match_source_byte_weights':True})
band,bq,bmap,bref=parts['Leather_Belt50'];bf=band['faces'];band_reference=bref[[bmap[int(i)] for i in range(len(band['positions']))]];allref=np.r_[body[ctx.clothesfaces],band_reference[bf]];sets=[]
for mn in parts:
    source,q,mapping,reference=parts[mn]
    if mn=='Hanging_Leather_Ends51':
        points=np.array(report['tail_reference_points']);posed_reference=reference[[mapping[int(i)] for i in source['used']]];dist,ii=cKDTree(posed_reference).query(points);assert dist.max()<5e-6,('tail reference mismatch',float(dist.max()),np.quantile(dist,[0,.5,1]).tolist());ids=np.array([mapping[int(source['used'][i])] for i in ii])
    else:
        ids=np.array([mapping[int(i)] for i in source['used']]);points=reference[ids]
    origins=points.copy()
    if mn=='Leather_Belt50':
        origins[:,:2]=center[:2];directions=points-origins;directions/=np.linalg.norm(directions,axis=1)[:,None];tri=body[ctx.shirtfaces]
    else:origins[:,0]=-.8;directions=np.tile([1.,0.,0.],(len(points),1));tri=allref
    hits=rays(origins,directions,tri);valid=np.array([h[0] for h in hits]);fi=np.array([h[1] for h in hits]);bc=np.array([h[2] for h in hits]);tt=tri[fi];n=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);sign=np.sign((n*directions).sum(1));sets.append((mn,q,ids,fi,bc,sign,valid));assert valid.sum()>len(valid)*.8,(mn,valid.sum(),len(valid))
rows=[]
for sample in ctx.bank:
    world=constrained_worlds(g,sample['clip'],sample['time']);bandpose=(sample['align']@np.c_[g.pose(bq,world),np.ones(len(bq['positions']))].T).T[:,:3];bp=bandpose[[bmap[int(i)] for i in range(len(band['positions']))]];triangles=np.r_[sample['body'][ctx.clothesfaces],bp[bf]]
    for mn,q,ids,fi,bc,sign,valid in sets:
        points=(sample['align']@np.c_[g.pose(q,world),np.ones(len(q['positions']))].T).T[:,:3][ids];tri=sample['body'][ctx.shirtfaces] if mn=='Leather_Belt50' else triangles;tt=tri[fi];cp=(tt*bc[:,:,None]).sum(1);normal=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);normal=normal/np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-12)*sign[:,None];gap=((points-cp)*normal).sum(1)
        # A rigid buckle can leave the original contact triangle's footprint.
        # Its infinite plane then ceases to be a physical collision surface.
        bary=points_to_barycentric(tt,points-gap[:,None]*normal);covered=valid&(bary.min(1)>=-1e-6)&(bary.max(1)<=1.000001);minimum=float(gap[covered].min()) if covered.any() else None;rows.append({'mesh':mn,'clip':sample['clip'],'time':sample['time'],'covered_vertices':int(covered.sum()),'original_contacts':int(valid.sum()),'minimum_unbounded_plane_clearance_mm':float(gap[valid].min()*1000),'minimum_contact_plane_clearance_mm':minimum*1000 if minimum is not None else None})
minimum=min(r['minimum_contact_plane_clearance_mm'] for r in rows if r['minimum_contact_plane_clearance_mm'] is not None)
assert minimum>-.2,sorted([r for r in rows if r['minimum_contact_plane_clearance_mm'] is not None],key=lambda x:x['minimum_contact_plane_clearance_mm'])[:5]
result={'passed':True,'compiled_geometry':geometry,'poses':len(ctx.bank),'mesh_pose_checks':len(rows),'minimum_sampled_contact_plane_clearance_mm':minimum,'samples':rows,'native_game_executed':False,'limit':'Vertex-to-authored-contact-plane checks, not a whole-scene intersection proof or native physics test.'};(ROOT/'reports/build91/belt_contact_audit.json').write_text(json.dumps(result,indent=2));print('BELT91 CONTACT PASS',len(rows),'mesh/pose checks; minimum mm',minimum)
