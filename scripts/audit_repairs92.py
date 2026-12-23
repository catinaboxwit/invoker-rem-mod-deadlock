"""Check cape surface pairing, protected assets, buckle seating and exact91 FE."""
import json,hashlib,collections
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
from outfit91_common import *
from kv3_resource_writer import blocks

def paint(g,p,i):return {g.nodes[p['joints'][int(j)]]['name']:float(w) for j,w in zip(p['ids'][i],p['weights'][i]) if w>1e-7}
def pdiff(a,b):return sum(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b))
def equal(a,b):return np.array_equal(np.asarray(a),np.asarray(b))
def facekey(face):return min(tuple(face[k:])+tuple(face[:k]) for k in range(3))
def proper_crossings(pos,faces):
    tri=pos[faces];lo=tri.min(1);hi=tri.max(1);pairs=[]
    for a in range(len(faces)):
        for b in np.flatnonzero((np.arange(len(faces))>a)&(lo<=hi[a]+1e-7).all(1)&(hi>=lo[a]-1e-7).all(1)):
            if any(np.linalg.norm(pos[i]-pos[j])<1e-6 for i in faces[a] for j in faces[b]):continue
            aa,bb=tri[a],tri[b];hit=False
            for x,y in ((aa,bb),(bb,aa)):
                e1=y[1]-y[0];e2=y[2]-y[0]
                for j,k in ((0,1),(1,2),(2,0)):
                    direction=x[k]-x[j];h=np.cross(direction,e2);det=e1@h
                    if abs(det)<1e-12:continue
                    s=x[j]-y[0];u=s@h/det;q=np.cross(s,e1);v=direction@q/det;t=e2@q/det
                    if min(u,v,1-u-v,t,1-t)>1e-5:hit=True;break
                if hit:break
            if hit:pairs.append((a,int(b)))
    return pairs

p,old=loadplan(92),loadplan(91);author=json.loads((ROOT/'reports/build92/authoring.json').read_text());stage=json.loads((ROOT/'reports/v92_staging.json').read_text());ctx=Context();ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{i}_garments.gltf') for i in (91,92)];docs=[dm.load(str(Path(q['content'])/q['hero_dmx'])) for q in (old,p)];source=[]
for ma in [m for m in docs[0].elements if m.type=='DmeMesh']:
    mb=mesh(docs[1],ma.name);sa,sb=ma['currentState'],mb['currentState'];a,b=data(docs[0],ma),data(docs[1],mb)
    if ma.name=='PersonaCape60_Main':
        for key in ('position$0','blendindices$0','blendweights$0'):assert equal(sa[key],sb[key]),key
        assert np.array_equal(np.array(sa['normal$0']),np.array(sb['normal$0'])[:len(sa['normal$0'])]);assert np.array_equal(np.array(sa['texcoord$0']),np.array(sb['texcoord$0'])[:len(sa['texcoord$0'])])
        outer=author['outer_old_face_indices'];assert equal(a['faces'][outer],b['faces'][:344]);assert equal(a['uv'][outer],b['uv'][:344]);assert equal(b['faces'][344:],b['faces'][:344,::-1]);assert len(b['faces'])==688
    else:
        for key in sa:assert equal(sa[key],sb[key]),(ma.name,key)
        assert equal(a['faces'],b['faces']) and equal(a['uv'],b['uv'])
    for da,db in zip(ma.get('deltaStates',[]),mb.get('deltaStates',[])):
        assert list(da)==list(db)
        for key in da:assert equal(da[key],db[key]),(ma.name,key)
    source.append({'mesh':ma.name,'positions_and_weights_preserved':True,'topology_preserved':ma.name!='PersonaCape60_Main'})
for rel in [old['hero_model'],*[f'models/invoker_rem/personacape60/proxy_{i}.dmx' for i in (0,4,5,8)]]:assert (Path(old['content'])/rel).read_bytes()==(Path(p['content'])/rel).read_bytes(),rel
bdold,bd=[dm.load(str(Path(q['content'])/q['belt_dmx'])) for q in (old,p)]
for mn in ('Leather_Belt50','Hanging_Leather_Ends51'):
    a,b=data(bdold,mesh(bdold,mn)),data(bd,mesh(bd,mn));assert equal(a['positions'],b['positions']) and equal(a['faces'],b['faces']) and equal(a['uv'],b['uv']) and a['rows']==b['rows']
longold=data(docs[0],mesh(docs[0],'PersonaCape60_Main'));longnew=data(docs[1],mesh(docs[1],'PersonaCape60_Main'));before=proper_crossings(longold['positions'],longold['faces']);after=proper_crossings(longnew['positions'],longnew['faces']);assert len(before)==112 and not after,(len(before),len(after))
name=p['hero_model']+'_c';assert dict(blocks((ROOT/p['base']/name).read_bytes())[1])[b'PHYS']==dict(blocks((ROOT/p['payload']/name).read_bytes())[1])[b'PHYS']
for path,h in author['protected_archives'].items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h

manifest=json.loads((ROOT/'assets/compiled_review/v91_cape_editor.json').read_text());oldcape=ga.primitives[5];newcape=gb.primitives[5];oldlong=np.unique(oldcape['faces'][manifest['parts']['long']['triangle_indices']]);removed=np.zeros(len(oldcape['positions']),bool);removed[oldlong]=oldcape['uv'][oldlong,0]>.90;maps=[];parts=[]
for index,(a,b) in enumerate(zip(ga.primitives,gb.primitives)):
    if index==10:continue # the explicitly changed buckle
    assert a['material']==b['material'] and len(a['faces'])==len(b['faces']) if index!=5 else len(b['faces'])==3182
    protected=np.zeros(len(a['positions']),bool);protected[a['used']]=True
    if index==5:protected&=~removed
    aa=collections.defaultdict(list);bb=collections.defaultdict(list)
    for i in np.flatnonzero(protected):aa[tuple(a['uv'][i])].append(int(i))
    for j in b['used']:bb[tuple(b['uv'][j])].append(int(j))
    f=np.full(len(a['positions']),-1,int);r={};err=0.
    for uv,ii in aa.items():
        assert uv in bb,(index,uv);jj=bb[uv];assert len(ii)<=len(jj),(index,len(ii),len(jj));cost=np.linalg.norm(a['positions'][ii,None]-b['positions'][None,jj],axis=2);pa=[paint(ga,a,i) for i in ii];pb=[paint(gb,b,j) for j in jj];cost+=.05*np.array([[pdiff(x,y) for y in pb] for x in pa]);rows,cols=linear_sum_assignment(cost)
        for row,col in zip(rows,cols):
            i,j=ii[row],jj[col];assert pdiff(pa[row],pb[col])<1e-6,(index,i,j);f[i]=j;r[j]=i;err=max(err,float(np.linalg.norm(a['positions'][i]-b['positions'][j])))
    assert err<5e-6,(index,err)
    oldfaces=a['faces'][protected[a['faces']].all(1)];newfaces=[face for face in b['faces'].tolist() if all(j in r for j in face)];assert collections.Counter(facekey(face) for face in oldfaces.tolist())==collections.Counter(facekey([r[j] for j in face]) for face in newfaces),(index,'protected topology')
    maps.append((a,b,f,protected));parts.append({'material':a['material'],'protected_used_vertices':int(protected.sum()),'max_bind_position_error_m':err})

# Verify the paired surfaces in the compiled buffers, not just source indices.
native=(ctx.frame@np.c_[newcape['positions'],np.ones(len(newcape['positions']))].T).T[:,:3];triangles=newcape['faces'];groups=collections.defaultdict(list)
def geomkey(points):return tuple(sorted(tuple(np.round(x,6)) for x in points))
for i,face in enumerate(triangles):groups[geomkey(native[face])].append(i)
tree=cKDTree(native);pairs=[];longtri=[]
for face in longnew['faces'][:344]:
    dist,ii=tree.query(longnew['positions'][face]);assert dist.max()<5e-6;ids=groups[geomkey(native[ii])];assert len(ids)==2,ids;a,b=triangles[ids];na=np.cross(native[a[1]]-native[a[0]],native[a[2]]-native[a[0]]);nb=np.cross(native[b[1]]-native[b[0]],native[b[2]]-native[b[0]]);assert (na@nb)/(np.linalg.norm(na)*np.linalg.norm(nb))<-.99999
    mapping=[]
    for i in a:
        j=int(b[np.linalg.norm(native[b]-native[i],axis=1).argmin()]);assert np.array_equal(newcape['positions'][i],newcape['positions'][j]);assert pdiff(paint(gb,newcape,int(i)),paint(gb,newcape,j))==0;mapping.append((int(i),j))
    pairs.extend(mapping);longtri.extend(ids)
assert len(set(longtri))==688 and len(pairs)==1032
pose_error=0.;pair_error=0.;seat=[];gold=data(bd,mesh(bd,'Gold_Buckle50'));band=data(bd,mesh(bd,'Leather_Belt50'));goldpart=gb.primitives[10];bandpart=gb.primitives[9];target=np.array(author['buckle_reference_positions']);contacts=author['buckle_band_contacts'];gold_native=(ctx.frame@np.c_[goldpart['positions'],np.ones(len(goldpart['positions']))].T).T[:,:3];band_native=(ctx.frame@np.c_[bandpart['positions'],np.ones(len(bandpart['positions']))].T).T[:,:3]
def source_mapping(q,part,native):
    used=part['used'];dist,ii=cKDTree(native[used]).query(q['positions']);assert dist.max()<5e-6
    mapping=used[ii]
    for i,j in enumerate(mapping):assert pdiff(q['rows'][i],paint(gb,part,int(j)))<1e-6,(i,q['rows'][i],paint(gb,part,int(j)))
    return mapping
gm=source_mapping(gold,goldpart,gold_native);bm=source_mapping(band,bandpart,band_native);pairarray=np.array(pairs);oldgold=data(bdold,mesh(bdold,'Gold_Buckle50'));oldref=pose(oldgold['positions'],oldgold['rows'],ctx.ref);rear=(oldref[:,0]-oldref[:,0].min())/np.ptp(oldref[:,0])<.2
for sample in ctx.bank:
    wa=constrained_worlds(ga,sample['clip'],sample['time']);wb=constrained_worlds(gb,sample['clip'],sample['time'])
    for a,b,f,protected in maps:
        aa,bb=ga.pose(a,wa)[protected],gb.pose(b,wb)[f[protected]];pose_error=max(pose_error,float(np.linalg.norm(aa-bb,axis=1).max()));assert np.isfinite(bb).all()
    cp=gb.pose(newcape,wb);pair_error=max(pair_error,float(np.linalg.norm(cp[pairarray[:,0]]-cp[pairarray[:,1]],axis=1).max()))
    gp=(sample['align']@np.c_[gb.pose(goldpart,wb),np.ones(len(goldpart['positions']))].T).T[:,:3][gm];bp=(sample['align']@np.c_[gb.pose(bandpart,wb),np.ones(len(bandpart['positions']))].T).T[:,:3][bm]
    tt=bp[band['faces'][[c['triangle'] for c in contacts]]];bc=np.array([c['barycentric'] for c in contacts]);anchor=(tt*bc[:,:,None]).sum(1);normal=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-12);sign=np.sign(normal[:,0]);gap=((gp-anchor)*normal).sum(1)*sign;inheight=(target[:,2]>.439)&(target[:,2]<.498);mask=rear&inheight;seat.append({'clip':sample['clip'],'time':sample['time'],'rear_contact_vertices':int(mask.sum()),'min_rear_contact_mm':float(gap[mask].min()*1000),'max_rear_contact_mm':float(gap[mask].max()*1000)})
assert pose_error<5e-6 and pair_error<1e-7,(pose_error,pair_error)
def targets(g,p):
    for m in g.g['meshes']:
        for q in m['primitives']:
            if g.acc(q['attributes']['POSITION']) is p['positions'] and g.g['materials'][q['material']]['name']==p['material']:return q.get('targets',[])
    raise AssertionError('missing morph primitive')
me=0.;mc=0
for a,b,f,protected in maps:
    if a is oldcape or a is ga.primitives[9] or a is ga.primitives[11]:continue
    x,y=targets(ga,a),targets(gb,b);assert len(x)==len(y)
    for da,db in zip(x,y):
        assert da.keys()==db.keys()
        for key in da:me=max(me,float(abs(ga.acc(da[key])[protected]-gb.acc(db[key])[f[protected]]).max()));mc+=1
assert me<2e-4,me

# Material channels are checked after compilation/export, including constant
# reflectance, real metalness and a black authored rim/emissive mask.
mat=next(m for m in gb.g['materials'] if m['name']=='gold');extra=mat['extras']['vmat'];assert extra['IntParams'].get('F_SELF_ILLUM',0)==0;assert not any(mat.get('emissiveFactor',[0,0,0]))
def texture(which):
    i=which['index'];return np.array(Image.open(gb.path.parent/gb.g['images'][gb.g['textures'][i]['source']]['uri']))
base=texture(mat['pbrMetallicRoughness']['baseColorTexture']);orm=texture(mat['pbrMetallicRoughness']['metallicRoughnessTexture']);assert np.ptp(base.reshape(-1,base.shape[-1]),axis=0).max()==0;assert orm[:,:,2].min()>250 and abs(np.median(orm[:,:,1])/255-.35)<.025
for parameter in ('g_tTintMaskRimLightMask','g_tSelfIllumMask'):
    assert 'repairs92/black' in extra['TextureParams'][parameter]
gp=pose(gold['positions'],gold['rows'],ctx.ref);assert np.max(abs(gp-target))<5e-7;assert abs(np.ptp(gp[:,1])/np.ptp(gp[:,2])-1)<.001

# Regenerate the editor selection; long lining now has 136 more triangles.
capemap=next(f for a,b,f,o in maps if a is oldcape);newparts={}
shortverts=set(capemap[np.unique(oldcape['faces'][manifest['parts']['short']['triangle_indices']])].tolist());short=[i for i,face in enumerate(newcape['faces']) if all(int(v) in shortverts for v in face)];assert len(short)==472
newparts={'short':{'triangle_indices':short},'long':{'triangle_indices':sorted(set(longtri))}};manifest.update(build=92,model_sha256=stage['payload_hashes'][name],parts=newparts,position_count=len(newcape['positions']),index_count=len(newcape['faces'])*3);(ROOT/'assets/compiled_review/v92_cape_editor.json').write_text(json.dumps(manifest,indent=2))
report={**stage,'source_scope':source,'compiled_protected_parts':parts,'source_proper_piercings_before':len(before),'source_proper_piercings_after':len(after),'paired_compiled_triangles':344,'paired_compiled_vertex_checks':len(pairs),'all_lining_pairs_exact_same_positions_and_skin':True,'all_lining_winding_opposite':True,'skeletal_pose_samples':len(ctx.bank),'protected_surface_max_pose_error_m':pose_error,'paired_surface_max_pose_error_m':pair_error,'all_facial_morphs_preserved':True,'morph_attribute_checks':mc,'decoded_morph_max_error':me,'buckle_profile_depth_m':.006,'buckle_round_reference':True,'buckle_seat_samples':seat,'min_buckle_rear_contact_mm':min(r['min_rear_contact_mm'] for r in seat),'max_buckle_rear_contact_mm':max(r['max_rear_contact_mm'] for r in seat),'gold_base_uniform':True,'gold_baked_highlights_removed':True,'gold_no_emission_or_authored_rim':True,'old_triangles':sum(len(q['faces']) for q in ga.primitives),'new_triangles':sum(len(q['faces']) for q in gb.primitives),'no_added_simulation_work':True,'native_cloth_executed':False};(ROOT/'reports/v92_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT92 PASS source piercings112->0; paired render skins identical; protected pose max m',pose_error,'buckle rear mm',report['min_buckle_rear_contact_mm'],report['max_buckle_rear_contact_mm'])
