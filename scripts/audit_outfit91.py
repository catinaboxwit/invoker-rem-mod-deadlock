"""Verify source scope, compiled geometry/materials, retained physics and poses."""
import json,copy,collections,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from outfit91_common import *
from patch_kv5_numbers53 import decode_numbers
from kv3_resource_writer import blocks

p=loadplan(91);old=loadplan(90);stage=json.loads((ROOT/'reports/v91_staging.json').read_text());cloth=json.loads((ROOT/'reports/build91/cloth_authoring.json').read_text());belt=json.loads((ROOT/'reports/build91/belt_authoring.json').read_text());ctx=Context();newdoc=dm.load(str(Path(p['content'])/p['hero_dmx']));hem=set(cloth['hem_changed_source_paint_ids']);bow=set(cloth['bow_source_ids']);source_checks=[]
def equal(a,b):return np.array_equal(np.asarray(a),np.asarray(b))
for ma in [e for e in ctx.hero.elements if e.type=='DmeMesh']:
    mb=mesh(newdoc,ma.name);a,b=data(ctx.hero,ma),data(newdoc,mb);assert equal(a['faces'],b['faces']) and equal(a['uv'],b['uv']),ma.name
    assert len(a['positions'])==len(b['positions'])
    active=hem if ma.name=='Invoker_Body' else bow if ma.name=='PersonaCape60_CollarBowTie' else set();outside=np.array([i not in active for i in range(len(a['positions']))]);assert equal(a['positions'][outside],b['positions'][outside]),ma.name
    assert all(a['rows'][i]==b['rows'][i] for i in np.flatnonzero(outside)),ma.name
    if ma.name=='PersonaCape60_CollarBowTie':
        ids=sorted(bow);pivot=np.array(cloth['bow_pivot_native_m']);assert np.max(abs(b['positions'][ids]-(pivot+(a['positions'][ids]-pivot)*1.4)))<2e-7
        assert a['rows']==b['rows']
    assert len(ma.get('deltaStates',[]))==len(mb.get('deltaStates',[]))
    for da,db in zip(ma.get('deltaStates',[]),mb.get('deltaStates',[])):
        assert list(da)==list(db)
        for key in da:assert equal(da[key],db[key]),(ma.name,key)
    sa,sb=ma['currentState'],mb['currentState']
    for key in sa:
        if ma.name=='Invoker_Body' and key in ('position$0','normal$0','normal$0Indices','blendindices$0','blendweights$0'):continue
        if ma.name=='PersonaCape60_CollarBowTie' and key=='position$0':continue
        assert equal(sa[key],sb[key]),(ma.name,key)
    source_checks.append({'mesh':ma.name,'edited_source_points':len(active),'protected_source_points':int(outside.sum())})
assert len(cloth['hem_cards'])==64 and len(hem)==256
for group in (0,4,5):
    rel=f'models/invoker_rem/personacape60/proxy_{group}.dmx';a=dm.load(str(Path(old['content'])/rel));b=dm.load(str(Path(p['content'])/rel));ma=next(e for e in a.elements if e.type=='DmeMesh');mb=next(e for e in b.elements if e.type=='DmeMesh')
    for key in ma['currentState']:assert equal(ma['currentState'][key],mb['currentState'][key]),(group,key)

# Check the binary PHYS against the exact permitted numeric patch list.
name=p['hero_model']+'_c';before=decode_numbers(dict(blocks((ROOT/p['base']/name).read_bytes())[1])[b'PHYS']);after=decode_numbers(dict(blocks((ROOT/p['payload']/name).read_bytes())[1])[b'PHYS']);wanted=copy.deepcopy(before);patches=json.loads((ROOT/'reports/build91/physics_patch.json').read_text())['patches']
for row in patches:
    obj=wanted
    for key in row['path'][:-1]:obj=obj[key]
    obj[row['path'][-1]]=row['value']
assert wanted==after
fa,fb=before['m_pFeModel'],after['m_pFeModel'];assert fa['m_CtrlName']==fb['m_CtrlName'] and len(fa['m_CtrlName'])==149
for key in ('m_NodeIntegrator','m_NodeInvMasses','m_TaperedCapsuleRigids','m_BoxRigids','m_TreeCollisionMasks'):assert fa[key]==fb[key],key
for path,h in cloth['protected_archives'].items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h

# Source channel packing is lossless; runtime compression is allowed its normal
# texture quantization. The compiled material must actually enable alpha test.
content=Path(p['content']);image=np.asarray(Image.open(content/'materials/models/invoker_rem/outfit91/body_cutout.png'));original_alpha=np.asarray(Image.open(ROOT/'assets/invoker_persona/full/invoker_kid_body_color_psd_77bd4cde.png'))[:,:,3];assert np.array_equal(image[:,:,3],original_alpha);assert cloth['body_rgb_unchanged']
ga,gb=ctx.g,Gltf(ROOT/'assets/compiled_review/v91_garments.gltf');material=next(m for m in gb.g['materials'] if m['name']=='invoker_kid_body');assert material['alphaMode']=='MASK' and material.get('alphaCutoff',.5)==.5
gold=next(m for m in gb.g['materials'] if m['name']=='gold');assert gold['pbrMetallicRoughness'].get('metallicFactor',1)==1;assert not any(gold.get('emissiveFactor',[0,0,0]));assert gold.get('alphaMode','OPAQUE')=='OPAQUE';assert next(m for m in gb.g['materials'] if m['name']=='leather').get('alphaMode','OPAQUE')=='OPAQUE'
gi=gold['pbrMetallicRoughness']['metallicRoughnessTexture']['index'];orm=np.asarray(Image.open(gb.path.parent/gb.g['images'][gb.g['textures'][gi]['source']]['uri']));assert orm[:,:,2].min()>250;assert abs(float(np.median(orm[:,:,1]))/255-.35)<.025

# Match retained render vertices by UV, expected source position and skin paint.
# Coincident book pages require paint in the assignment, not position alone.
def paint(g,q,i):return {g.nodes[q['joints'][int(j)]]['name']:float(w) for j,w in zip(q['ids'][i],q['weights'][i]) if w>1e-7}
def distance(a,b):return sum(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b))
lookup={}
for mn in ('Invoker_Body','PersonaCape60_CollarBowTie'):
    table=collections.defaultdict(list)
    for source_name in (mn,) if mn=='Invoker_Body' else ('PersonaCape60_CollarBowTie','PersonaCape60_Main','DetachedShort72'):
        a,b=data(ctx.hero,mesh(ctx.hero,source_name)),data(newdoc,mesh(newdoc,source_name))
        for face,uv in zip(a['faces'],a['uv']):
            for i,t in zip(face,uv):table[tuple(np.round(t,5))].append((a['positions'][i],b['positions'][i],a['rows'][i],b['rows'][i],int(i)))
    lookup[mn]=table
maps=[];parts=[];maxpaint=0.;cape_source=[]
for x,y in zip(ga.primitives[:9],gb.primitives[:9]):
    assert x['material']==y['material'] and len(x['positions'])==len(y['positions']) and len(x['faces'])==len(y['faces'])
    expected=x['positions'].copy();pa=[paint(ga,x,i) for i in range(len(expected))];changed=np.zeros(len(expected),bool);table=lookup.get('Invoker_Body' if x is ctx.body else 'PersonaCape60_CollarBowTie' if x['material']=='persona_cape60' else '')
    if table:
        native=(ctx.frame@np.c_[x['positions'],np.ones(len(expected))].T).T[:,:3]
        for i,(uv,point) in enumerate(zip(x['uv'],native)):
            candidates=table.get(tuple(np.round([uv[0],1-uv[1]],5)),table.get(tuple(np.round(uv,5))))
            if not candidates:
                keys=np.array(list(table));dv=np.minimum(np.linalg.norm(keys-uv,axis=1),np.linalg.norm(keys-[uv[0],1-uv[1]],axis=1));candidates=[c for k in np.flatnonzero(dv<.0015) for c in table[tuple(keys[k])]]
            assert candidates,(x['material'],i,uv)
            c=min(candidates,key=lambda c:np.linalg.norm(c[0]-point)*1e5+distance(c[2],pa[i]));assert np.linalg.norm(c[0]-point)<5e-6
            if x['material']=='persona_cape60':cape_source.append(c[4])
            changed[i]=np.linalg.norm(c[0]-c[1])>1e-8 or distance(c[2],c[3])>1e-7
            expected[i]=(np.linalg.inv(ctx.frame)@np.r_[point+c[1]-c[0],1])[:3]
            if changed[i]:pa[i]=c[3]
    aa=collections.defaultdict(list);bb=collections.defaultdict(list)
    for i,uv in enumerate(x['uv']):aa[tuple(uv)].append(i)
    for i,uv in enumerate(y['uv']):bb[tuple(uv)].append(i)
    assert aa.keys()==bb.keys();f=np.zeros(len(expected),int);r=np.zeros(len(y['positions']),int)
    for uv,ii in aa.items():
        jj=bb[uv];assert len(ii)==len(jj);cost=np.linalg.norm(expected[ii,None]-y['positions'][None,jj],axis=2);pb=[paint(gb,y,j) for j in jj];cost+=.05*np.array([[distance(pa[i],row) for row in pb] for i in ii]);rows,cols=linear_sum_assignment(cost)
        for row,col in zip(rows,cols):f[ii[row]]=jj[col];r[jj[col]]=ii[row]
    error=float(np.linalg.norm(expected-y['positions'][f],axis=1).max());assert error<5e-6,(x['material'],error)
    for i,j in enumerate(f):
        diff=distance(pa[i],paint(gb,y,int(j)));maxpaint=max(maxpaint,diff);assert diff<.025 if changed[i] else diff<1e-6,(x['material'],i,diff)
    def facesig(faces):return collections.Counter(min(tuple(face[k:])+tuple(face[:k]) for k in range(3)) for face in faces.tolist())
    assert facesig(x['faces'])==facesig(r[y['faces']]),x['material']
    maps.append((x,y,f,r,~changed));parts.append({'material':x['material'],'vertices':len(expected),'triangles':len(x['faces']),'changed_render_vertices':int(changed.sum()),'compiled_position_error_m':error})

pose_error=0.;reference_hem_error=0.;pose_samples=0
for sample in ctx.bank:
    world=constrained_worlds(gb,sample['clip'],sample['time']);wa=sample['world']
    for x,y,f,r,outside in maps:
        a,b=ga.pose(x,wa),gb.pose(y,world)[f];assert np.isfinite(b).all();pose_error=max(pose_error,float(np.linalg.norm(a[outside]-b[outside],axis=1).max()))
        if x is ctx.body and sample['clip']=='weapon_stand_idle' and sample['time']==0:reference_hem_error=float(np.linalg.norm(a-b,axis=1).max())
    for q in gb.primitives[9:]:assert np.isfinite(gb.pose(q,world)).all()
    pose_samples+=1
assert pose_error<5e-6,pose_error
assert reference_hem_error<.001,reference_hem_error

def targets(g,p):
    for m in g.g['meshes']:
        for q in m['primitives']:
            if g.acc(q['attributes']['POSITION']) is p['positions'] and g.g['materials'][q['material']]['name']==p['material']:return q.get('targets',[])
    raise AssertionError('missing morph primitive')
me=0.;mc=0
for x,y,f,r,outside in maps:
    a,b=targets(ga,x),targets(gb,y);assert len(a)==len(b)
    for da,db in zip(a,b):
        assert da.keys()==db.keys()
        for k in da:me=max(me,float(abs(ga.acc(da[k])[r]-gb.acc(db[k])).max()));mc+=1
assert me<2e-4,me

# Closed solids are checked after welding coincident UV seams; material splits
# in the compiled buffer do not themselves imply open geometry.
bd=dm.load(str(content/p['belt_dmx']));solids=[]
for mn in ('Leather_Belt50','Hanging_Leather_Ends51','Gold_Buckle50'):
    q=data(bd,mesh(bd,mn));pos=q['positions'];faces=q['faces']
    if mn=='Gold_Buckle50':pos,ix=np.unique(np.round(pos,7),axis=0,return_inverse=True);faces=ix[faces]
    edges=collections.Counter(tuple(sorted((int(a),int(b)))) for face in faces for a,b in zip(face,np.roll(face,1)));bad=sum(v!=2 for v in edges.values());assert bad==0,(mn,bad)
    triangle=pos[faces];area=np.linalg.norm(np.cross(triangle[:,1]-triangle[:,0],triangle[:,2]-triangle[:,0]),axis=1)/2;assert area.min()>1e-11,(mn,float(area.min()));volume=float(np.einsum('ij,ij->i',triangle[:,0],np.cross(triangle[:,1],triangle[:,2])).sum()/6);assert volume>0,(mn,volume)
    solids.append({'mesh':mn,'positions':len(pos),'triangles':len(faces),'nonmanifold_or_boundary_edges':bad,'signed_volume_m3':volume})
goldpart=data(bd,mesh(bd,'Gold_Buckle50'));goldref=pose(goldpart['positions'],goldpart['rows'],ctx.ref);wh=np.ptp(goldref,axis=0)[1:];assert abs(wh[0]/wh[1]-1)<.001;assert np.max(abs(wh-np.array(belt['original_buckle_width_height_m'])))<1e-5
assert belt['tail_thickness_m']==.003 and belt['band_thickness_m']==.004
assert np.max(abs(np.array(belt['original_tail_extent_m'])[1:]-np.array(belt['new_tail_reference_extent_m'])[1:]))<1e-6

cape,newcape,capemap=next((x,y,f) for x,y,f,r,o in maps if x['material']=='persona_cape60');manifest=json.loads((ROOT/'assets/compiled_review/v90_cape_editor.json').read_text());newparts={}
for label,info in manifest['parts'].items():
    vertices=set(capemap[np.unique(cape['faces'][info['triangle_indices']])].tolist());selection=[i for i,face in enumerate(newcape['faces']) if all(int(v) in vertices for v in face)];assert len(selection)==len(info['triangle_indices']);newparts[label]={'triangle_indices':selection}
manifest.update(build=91,model_sha256=stage['payload_hashes'][name],parts=newparts,position_count=len(newcape['positions']),index_count=len(newcape['faces'])*3);(ROOT/'assets/compiled_review/v91_cape_editor.json').write_text(json.dumps(manifest,indent=2))
tri_old=sum(len(q['faces']) for q in ga.primitives);tri_new=sum(len(q['faces']) for q in gb.primitives)
report={**stage,'source_scope_checks':source_checks,'compiled_parts':parts,'protected_surface_max_pose_error_m':pose_error,'skeletal_pose_samples':pose_samples,'hem_cards':64,'hem_reference_max_error_m':reference_hem_error,'original_alpha_channel_byte_exact':True,'body_rgb_source_unchanged':True,'compiled_body_alpha_test_enabled':True,'bow_uniform_scale':1.4,'front_button_and_rear_cape_preserved':True,'gold_reflective_without_emission':True,'buckle_width_height_m':wh.tolist(),'belt_closed_solids':solids,'original_tail_width_and_height_restored':True,'all_facial_morphs_preserved':True,'morph_attribute_checks':mc,'decoded_morph_max_error':me,'old_triangles':tri_old,'new_triangles':tri_new,'triangle_increase':tri_new-tri_old,'old_material_draw_parts':len(ga.primitives),'new_material_draw_parts':len(gb.primitives),'new_guards_or_simulated_controls':0,'physics_exact_except_listed_front_bow_spatial_fields':True,'physics_numeric_patch_count':len(patches),'old_archives_hash_verified':True,'native_cloth_executed':False,'collision_claim_limit':'Offline fit/pose samples and visual review; not a proof for every game animation or native cloth state.'}
(ROOT/'reports/v91_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT91 PASS',pose_samples,'poses; protected max m',pose_error,'; triangles',tri_old,'->',tri_new)
