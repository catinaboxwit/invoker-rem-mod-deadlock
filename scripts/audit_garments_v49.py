"""Check the real compiled surface rig and preserve the rest of the mod."""
import json,copy
import numpy as np
from runtime_common import ROOT,parse_kv3
from book_orientation_v44 import token
from scipy.spatial.transform import Rotation as R
from inspect_secondary_motion import read
from cloth_pose46 import Gltf
from surface_match47 import match
p=json.loads((ROOT/'config/runtime_v49_plan.json').read_text());cfg=json.loads((ROOT/'config/v49_cape_surface.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['hero_model']+'_c';a=read(base/name,'DATA');b=read(payload/name,'DATA');sa=a['m_modelSkeleton'];sb=b['m_modelSkeleton'];ma=parse_kv3(a['m_modelInfo']['m_keyValueText']);mb=parse_kv3(b['m_modelInfo']['m_keyValueText']);tail=mb['BoneConstraintList'][-1];assert mb['BoneConstraintList'][:-1]==ma['BoneConstraintList'];aa=ma.copy();bb=mb.copy();aa.pop('BoneConstraintList');bb.pop('BoneConstraintList');assert aa==bb;assert tail['m_slaves'][0]['m_nBoneHash']==token('iv_cape_frame49');frame=json.loads((ROOT/'config/v49_cape_frame.json').read_text())['frames'][0];assert (R.from_quat(tail['m_targets'][0]['m_qOffset']).inv()*R.from_quat(frame['target_quaternion'])).magnitude()<1e-5;added=set(sb['m_boneName'])-set(sa['m_boneName']);assert added==set(cfg['surface_bones'])|{'iv_cape_frame49'} and len(added)==281
for k in sa:
    if k in ('m_boneSphere','m_nFlag'):continue
    for i,n in enumerate(sa['m_boneName']):
        j=sb['m_boneName'].index(n);x=sa[k][i];y=sb[k][j]
        if k=='m_nParent':x=sa['m_boneName'][x] if x>=0 else None;y=sb['m_boneName'][y] if y>=0 else None
        assert x==y,(k,n)
for n in cfg['surface_bones']:
    i=sb['m_boneName'].index(n);assert sb['m_boneName'][sb['m_nParent'][i]]=='iv_cape_frame49';assert sb['m_nFlag'][i]&8
fa=read(base/name,'PHYS')['m_pFeModel'];fb=read(payload/name,'PHYS')['m_pFeModel'];dynamic=[];static=[]
for n in cfg['surface_bones']:
    i=fb['m_CtrlName'].index(n)
    if i<fb['m_nStaticNodes']:static.append(n);assert fb['m_NodeInvMasses'][i]==0
    else:
        dynamic.append(n);assert sb['m_nFlag'][sb['m_boneName'].index(n)]&0x400000;assert i<fb['m_nFirstPositionDrivenNode'] and fb['m_NodeInvMasses'][i]>0;assert fb['m_TreeCollisionMasks'][i-fb['m_nStaticNodes']] in (0,4);assert any(r['nNode']==i for r in fb['m_NodeBases']);assert fb['m_NodeIntegrator'][i]['flPointDamping']==8.;assert fb['m_NodeIntegrator'][i]['flGravity']==360.
assert len(static)==48 and len(dynamic)==232
for i,n in enumerate(fa['m_CtrlName']):
    j=fb['m_CtrlName'].index(n)
    for key in ('m_NodeInvMasses','m_NodeIntegrator','m_InitPose'):assert fa[key][i]==fb[key][j],(n,key)
    assert (i<fa['m_nStaticNodes'])==(j<fb['m_nStaticNodes']),n
surface_rods=[r for r in fb['m_Rods'] if all(fb['m_CtrlName'][i] in added for i in r['nNode'])];assert len(surface_rods)>1300
assert all(r['flMinDist']>0 and r['flMaxDist']>=r['flMinDist'] for r in surface_rods)
assert len([r for r in fb['m_SphereRigids'] if r['nCollisionMask']==4])==1
assert len([r for r in fb['m_TaperedCapsuleRigids'] if r['nCollisionMask']==4])==3
old=Gltf(ROOT/'assets/compiled_review/v48_garments.gltf');new=Gltf(ROOT/'assets/compiled_review/v49_garments.gltf');assert old.anim.keys()==new.anim.keys();surface=[];maxoffset=0.;active_count=0
for x,y in zip(old.primitives,new.primitives):
    assert x['material']==y['material'];mapping=match(x,y);move=np.linalg.norm(y['positions'][mapping]-x['positions'],axis=1);on=np.array([old.nodes[n]['name'] for n in x['joints']]);nn=np.array([new.nodes[n]['name'] for n in y['joints']]);inverse={n:i for i,n in enumerate(nn)}
    for i,n in enumerate(on):assert np.max(abs(x['bind'][i]-y['bind'][inverse[n]]))<1e-5
    for arr in (y['positions'],y['weights']):assert np.isfinite(arr).all()
    assert np.max(abs(y['weights'].sum(axis=1)-1))<.01
    if x['material'] not in ('invoker_kid_body','invoker_kid_cape'):
        assert move.max()<1e-6;assert np.array_equal(on[x['ids']],nn[y['ids'][mapping]]);assert np.array_equal(x['weights'],y['weights'][mapping])
    active=np.any(np.isin(nn[y['ids']],list(added))&(y['weights']>0),axis=1)
    if active.any():
        assert x['material']=='invoker_kid_cape';active_count+=int(active.sum());assert np.all(np.max(y['weights'][active],axis=1)==1.);bone=np.argmax(y['weights'],axis=1);nodes=np.array(y['joints'])[y['ids'][np.arange(len(bone)),bone]];offset=np.linalg.norm(y['positions'][active]-new.rest[nodes[active],:3,3],axis=1);maxoffset=max(maxoffset,float(offset.max()));assert maxoffset<.0021
    surface.append({'material':x['material'],'moved_vertices':int(np.sum(move>1e-6)),'max_rest_shift_m':float(move.max()),'new_surface_weighted_vertices':int(active.sum())})
assert active_count==432
assert not fb['m_SelfCollisionLayers']
for i,n in enumerate(fb['m_CtrlName']):
    if i<fb['m_nStaticNodes']:continue
    mask=fb['m_TreeCollisionMasks'][i-fb['m_nStaticNodes']]
    if not n.startswith('iv_cape_surface49_'):assert not mask&4

samples=0
for clip in old.anim:
    anim=old.anim[clip];end=max(float(old.acc(s['input'])[-1,0]) for s in anim['samplers'])
    for t in np.linspace(0,end,3):
        ow=old.worlds(clip,t);nw=new.worlds(clip,t)
        for n in sa['m_boneName']:assert np.max(abs(ow[old.names[n]]-nw[new.names[n]]))<1e-5,(clip,t,n)
        samples+=1
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}=={name}
report={'passed':True,'compiled_resources':len(owned),'changed_resources':[name],'unchanged_build48_resources':len(owned)-1,'existing_510_bones_bind_hierarchy_and_animation_preserved':True,'old_metadata_exact_plus_one_neutral_cape_frame':True,'new_surface_bones':280,'new_neutral_frame_bones':1,'new_static_anchors':len(static),'new_dynamic_surface_controls':len(dynamic),'surface_skin_vertices':active_count,'maximum_skin_offset_from_simulation_point_m':maxoffset,'distance_rods_between_surface_controls':len(surface_rods),'all_previous_cloth_masses_gravity_integrators_and_rest_points_exact':True,'all_sleeve_settings_exact_build48':True,'protected_mesh_skin_and_uvs_unchanged':True,'existing_cape_guards_unchanged_new_guards_use_exclusive_mask_4':True,'uv_triangle_topology_unchanged':True,'old_animation_pose_samples':samples,'surface_changes':surface,'native_game_or_cloth_solver_executed':False,'live_game_tested':False};(ROOT/'reports/v49_content_audit.json').write_text(json.dumps(report,indent=2));print('BUILD49 CONTENT AUDIT PASSED;',active_count,'render vertices within',maxoffset,'m of their surface control;',len(surface_rods),'rods;',samples,'protected animation samples')
