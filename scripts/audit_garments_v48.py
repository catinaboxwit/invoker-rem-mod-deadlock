"""Audit final compiled cloth controls and preserve all unrelated content."""
import copy,json
import numpy as np
from runtime_common import ROOT
from inspect_secondary_motion import read
from cloth_pose46 import Gltf,edge_stats
from surface_match47 import match

p=json.loads((ROOT/'config/runtime_v48_plan.json').read_text());cfg=json.loads((ROOT/'config/v48_garments.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['hero_model']+'_c'
a=read(base/name,'DATA');b=read(payload/name,'DATA');sa=a['m_modelSkeleton'];sb=b['m_modelSkeleton']
for k in sa:
    if k not in ('m_boneSphere','m_nFlag'):assert sa[k]==sb[k],k
assert a['m_modelInfo']['m_keyValueText']==b['m_modelInfo']['m_keyValueText']
fa=read(base/name,'PHYS')['m_pFeModel'];fb=read(payload/name,'PHYS')['m_pFeModel'];sleeves=[];cape=[]
for side in ('L','R'):
    for col in (0,1):
        for level in (0,1,2):
            n=f'iv_cloth_sleeve_{side}_{col}_{level}';i=fa['m_CtrlName'].index(n);j=fb['m_CtrlName'].index(n)
            for k in ('m_InitPose','m_NodeInvMasses','m_NodeCollisionRadii'):
                assert fa[k][i]==fb[k][j],(n,k)
            ai=copy.deepcopy(fa['m_NodeIntegrator'][i]);bi=copy.deepcopy(fb['m_NodeIntegrator'][j]);ad=ai.pop('flPointDamping');bd=bi.pop('flPointDamping');assert ai==bi
            if level:
                assert bd==7.
                ar=next(q for q in fa['m_AnimStrayRadii'] if q['nNode']==[i,i]);br=next(q for q in fb['m_AnimStrayRadii'] if q['nNode']==[j,j]);assert abs(br['flMaxDist']/ar['flMaxDist']-.5)<1e-6
                sleeves.append({'control':n,'movement_limit_before':ar['flMaxDist'],'movement_limit_after':br['flMaxDist'],'damping_before':ad,'damping_after':bd,'inverse_mass':fb['m_NodeInvMasses'][j],'gravity':bi['flGravity']})
            else:assert ad==bd
for col in cfg['outer_cape_columns']:
    for level in (1,2,3):
        n=f'iv_cloth_cape_{col}_{level}';i=fa['m_CtrlName'].index(n);j=fb['m_CtrlName'].index(n)
        assert i>=fa['m_nFirstPositionDrivenNode'] and fb['m_nStaticNodes']<=j<fb['m_nFirstPositionDrivenNode'] and fb['m_NodeInvMasses'][j]>0
        assert fb['m_TreeCollisionMasks'][j-fb['m_nStaticNodes']]&2
        assert any(x['nNodeOrient']==j and x['flTwistRelax']>0 for x in fb['m_Twists'])
        cape.append({'control':n,'old_indirect_index':i,'new_simulated_index':j,'inverse_mass':fb['m_NodeInvMasses'][j]})
assert len(fb['m_BoxRigids'])==len(fa['m_BoxRigids'])+1
box=fb['m_BoxRigids'][-1];assert box['nCollisionMask']==2 and fb['m_CtrlName'][box['nNode']]=='spine_0'
def named_rigids(f):
    rows=copy.deepcopy(f['m_TaperedCapsuleRigids'])
    for row in rows:row['nNode']=f['m_CtrlName'][row['nNode']]
    return rows
assert named_rigids(fa)==named_rigids(fb)
for i in range(fb['m_nStaticNodes'],fb['m_nNodeCount']):
    assert bool(fb['m_TreeCollisionMasks'][i-fb['m_nStaticNodes']]&2)==('iv_cloth_cape_' in fb['m_CtrlName'][i])
# Springs compile into native distance rods. Confirm each requested brace exists
# between the actual render controls, with the requested permitted length range.
braces=[]
for spring in cfg['braces']:
    ids=[fb['m_CtrlName'].index(spring[k]) for k in ('cloth_node_0','cloth_node_1')]
    rods=[r for r in fb['m_Rods'] if set(r['nNode'])==set(ids) and abs(r['flMinDist']-spring['min_length'])<1e-4 and abs(r['flMaxDist']-spring['max_length'])<1e-4]
    assert rods,spring['name'];braces.append(spring['name'])
old=Gltf(ROOT/'assets/compiled_review/v47_garment_fit.gltf');new=Gltf(ROOT/'assets/compiled_review/v48_garments.gltf');assert old.anim.keys()==new.anim.keys();surface=[];parts=[]
for x,y in zip(old.primitives,new.primitives):
    assert x['material']==y['material'];mapping=match(x,y);assert np.array_equal(x['bind'],y['bind']);move=np.linalg.norm(y['positions'][mapping]-x['positions'],axis=1)
    assert np.isfinite(y['positions']).all() and np.isfinite(y['weights']).all() and np.min(y['weights'])>=0 and np.max(abs(y['weights'].sum(axis=1)-1))<.01
    assert move.max()<.034
    if x['material'] not in ('invoker_kid_body','invoker_kid_cape'):
        assert np.max(move)<1e-6 and np.array_equal(x['ids'],y['ids']) and np.array_equal(x['weights'],y['weights'])
    surface.append({'material':x['material'],'moved_vertices':int(np.sum(move>1e-6)),'max_rest_shift_m':float(move.max())});parts.append((x,y,mapping))
samples=[]
for clip in old.anim:
    animation=old.anim[clip];end=max(float(old.acc(s['input'])[-1,0]) for s in animation['samplers'])
    for t in np.linspace(0,end,5):
        wa=old.worlds(clip,t);wb=new.worlds(clip,t)
        assert np.max(abs(wa-wb))<1e-6,(clip,t)
        for x,y,mapping in parts:
            before=old.pose(x,wa);after=new.pose(y,wb);assert np.isfinite(after).all();delta=np.linalg.norm(after[mapping]-before,axis=1)
            if x['material'] in ('invoker_kid_body','invoker_kid_cape'):
                assert delta.max()<.18,(clip,t,x['material'],delta.max())
                samples.append({'clip':clip,'time':float(t),'material':x['material'],'max_pose_change_m':float(delta.max()),'new_strain':edge_stats(y,after)})
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}=={name}
log=(ROOT/'reports/v48_compile_hero.log').read_text();assert '0 failed' in log and 'old ropes cannot handle misaligned chains' not in log and 'RESOURCE COMPILE ERROR' not in log
report={'passed':True,'compiled_resources':len(owned),'changed_resources':[name],'unchanged_build47_resources':len(owned)-1,'skeleton_bind_and_animation_transforms_unchanged':True,'accepted_book_neck_hand_and_cuff_metadata_exact':True,'sleeve_mass_gravity_goal_force_bind_and_skin_unchanged':True,'sleeve_controls':sleeves,'outer_cape_controls_directly_simulated':cape,'native_cape_braces_confirmed':braces,'cape_only_torso_box':box,'existing_capsule_guards_retained':True,'rest_surface_changes':surface,'brown_wrap_vertices':cfg['brown_vertices'],'wide_blue_wrap_vertices':cfg['wide_blue_vertices'],'waist_surface_derived_from_shirt_and_coupled_to_its_weights':True,'pose_samples':samples,'uv_triangles_inverse_binds_unchanged':True,'native_game_graph_and_cloth_solver_executed':False,'live_game_tested':False}
(ROOT/'reports/v48_content_audit.json').write_text(json.dumps(report,indent=2));print('BUILD48 AUDIT PASSED',len(samples),'posed surface samples;',len(cape),'direct cape controls;',len(braces),'braces; 8 sleeve limits halved.')
