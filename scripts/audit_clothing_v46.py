"""Check actual compiled vertices, clothing strain and preservation contracts."""
import copy,json
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from cloth_pose46 import Gltf,edge_stats
p=json.loads((ROOT/'config/runtime_v46_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['hero_model']+'_c';owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==previous;changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={name};a=read(base/name,'DATA');b=read(payload/name,'DATA');aa=copy.deepcopy(a);bb=copy.deepcopy(b);aa['m_modelSkeleton'].pop('m_boneSphere');bb['m_modelSkeleton'].pop('m_boneSphere');assert aa==bb;assert dict(blocks((base/name).read_bytes())[1])[b'PHYS']==dict(blocks((payload/name).read_bytes())[1])[b'PHYS']
old=Gltf(ROOT/'assets/compiled_review/v42_open_book.gltf');new=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');assert old.anim.keys()==new.anim.keys();assert len(old.primitives)==len(new.primitives);skin_changes=[]
for x,y in zip(old.primitives,new.primitives):
    assert x['material']==y['material'] and x['joints']==y['joints'];assert np.array_equal(x['faces'],y['faces']);assert np.max(abs(x['positions']-y['positions']))<5e-7;assert np.array_equal(x['uv'],y['uv']);assert np.array_equal(x['bind'],y['bind']);nx=len(x['positions']);sx=np.zeros((nx,len(x['joints'])));sy=sx.copy()
    for k in range(4):np.add.at(sx,(np.arange(nx),x['ids'][:,k]),x['weights'][:,k]);np.add.at(sy,(np.arange(nx),y['ids'][:,k]),y['weights'][:,k])
    delta=np.max(abs(sx-sy),axis=1);count=int(np.sum(delta>1e-6));skin_changes.append({'material':x['material'],'changed_compiled_vertices':count});names=[old.nodes[n].get('name','') for n in x['joints']];locked=[i for i,n in enumerate(names) if n.startswith(('iv_cloth','finger','hand','ankle','neck','head'))];pins=sx[:,locked].sum(axis=1)>1e-5;assert delta[pins].max(initial=0)<1e-6,(x['material'],delta[pins].max())
    if x['material'] not in ('invoker_kid_body','invoker_kid_cape','invoker_kid_sleeves'):assert count==0
records=[];totals={};regions={};worlderr=0
for clip,a in old.anim.items():
    end=max(float(old.acc(s['input'])[-1,0]) for s in a['samplers'])
    for t in np.linspace(0,end,9):
        wo=old.worlds(clip,t);wn=new.worlds(clip,t);worlderr=max(worlderr,float(np.max(abs(wo-wn))));assert np.max(abs(wo-wn))<1e-6
        for x,y in zip(old.primitives,new.primitives):
            if x['material'] not in ('invoker_kid_body','invoker_kid_cape','invoker_kid_sleeves'):continue
            before=old.pose(x,wo);after=new.pose(y,wn);sa=edge_stats(x,before);sb=edge_stats(x,after);move=float(np.max(np.linalg.norm(after-before,axis=1)));assert move<.03 if x['material']=='invoker_kid_body' else move<.022,(x['material'],clip,move)
            total=totals.setdefault(x['material'],{'bad_edges_before':0,'bad_edges_after':0,'maximum_surface_change_m':0.,'worst_p99_before':0.,'worst_p99_after':0.});total['bad_edges_before']+=sa['above_1_3']+sa['below_0_7'];total['bad_edges_after']+=sb['above_1_3']+sb['below_0_7'];total['maximum_surface_change_m']=max(total['maximum_surface_change_m'],move);total['worst_p99_before']=max(total['worst_p99_before'],sa['p99']);total['worst_p99_after']=max(total['worst_p99_after'],sb['p99']);records.append({'clip':clip,'time':float(t),'material':x['material'],'before':sa,'after':sb})
            if x['material']=='invoker_kid_body':
                names=np.array([old.nodes[n].get('name','') for n in x['joints']])
                for region,parts in [('lower_shirt_waist',('pelvis','spine_0','spine_1')),('shoulder_shirt',('clavicle_L','clavicle_R','arm_upper_L','arm_upper_R')),('trousers',('leg_upper_L','leg_upper_R','leg_lower_L','leg_lower_R'))]:
                    mask=np.sum(x['weights']*np.isin(names[x['ids']],parts),axis=1)>.5;r0=edge_stats(x,before,mask);r1=edge_stats(x,after,mask);r=regions.setdefault(region,{'bad_edges_before':0,'bad_edges_after':0,'worst_p99_before':0.,'worst_p99_after':0.});r['bad_edges_before']+=r0['above_1_3']+r0['below_0_7'];r['bad_edges_after']+=r1['above_1_3']+r1['below_0_7'];r['worst_p99_before']=max(r['worst_p99_before'],r0['p99']);r['worst_p99_after']=max(r['worst_p99_after'],r1['p99'])
for total in totals.values():assert total['bad_edges_after']<total['bad_edges_before']
for total in regions.values():assert total['bad_edges_after']<total['bad_edges_before']
report={'passed':True,'compiled_resources':len(owned),'changed_resources':sorted(changed),'unchanged_build45_resources':len(owned)-1,'rest_position_difference_under_half_micrometre':True,'uv_triangles_inverse_binds_exact':True,'all_texture_material_and_animation_resource_bytes_exact_build45':True,'existing_cloth_physics_block_byte_identical':True,'gameplay_skeleton_bind_and_procedural_book_claw_neck_metadata_preserved':True,'bone_influence_bounds_regenerated_for_corrected_paint':True,'protected_cloth_hand_finger_boot_head_skin_weights_exact':True,'compiled_skin_changes':skin_changes,'pose_samples':len(old.anim)*9,'maximum_animation_world_matrix_difference':worlderr,'surface_comparisons':totals,'reported_area_comparisons':regions,'records':records,'native_game_graph_or_cloth_executed':False,'live_game_tested':False};(ROOT/'reports/v46_content_audit.json').write_text(json.dumps(report,indent=2));print('CLOTHING AUDIT PASSED',json.dumps({'surface':totals,'regions':regions},indent=2))
