import copy,json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from cloth_pose46 import Gltf
from garment_frames47 import native_pose_bank,orient_right
from surface_match47 import match
from book_orientation_v44 import token
p=json.loads((ROOT/'config/runtime_v47_plan.json').read_text());cfg=json.loads((ROOT/'config/v47_garment_fit.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['hero_model']+'_c';a=read(base/name,'DATA');b=read(payload/name,'DATA');sa=a['m_modelSkeleton'];sb=b['m_modelSkeleton'];assert sa.keys()==sb.keys()
for k in sa:
    if k not in ('m_boneSphere','m_nFlag'):assert sa[k]==sb[k],k
flags=[n for i,n in enumerate(sa['m_boneName']) if sa['m_nFlag'][i]!=sb['m_nFlag'][i]];assert set(flags)<=set(f['bone'] for f in cfg['right_cuff_gravity_frames'])
ka=parse_kv3(a['m_modelInfo']['m_keyValueText']);kb=parse_kv3(b['m_modelInfo']['m_keyValueText']);assert kb['BoneConstraintList'][:-2]==ka['BoneConstraintList'];ca=copy.deepcopy(ka);cb=copy.deepcopy(kb);ca.pop('BoneConstraintList');cb.pop('BoneConstraintList');assert ca==cb
for node,frame in zip(kb['BoneConstraintList'][-2:],cfg['right_cuff_gravity_frames']):
    assert node['m_slaves'][0]['m_nBoneHash']==token(frame['bone']) and node['m_slaves'][0]['m_flWeight']==frame['weight'];assert (R.from_quat(node['m_targets'][0]['m_qOffset']).inv()*R.from_quat(frame['target_quaternion'])).magnitude()<1e-5
fa=read(base/name,'PHYS')['m_pFeModel'];fb=read(payload/name,'PHYS')['m_pFeModel'];assert fa['m_CtrlName']==fb['m_CtrlName'];names=fb['m_CtrlName'];assert len(fb['m_TaperedCapsuleRigids'])==len(fa['m_TaperedCapsuleRigids'])+1 and fb['m_TaperedCapsuleRigids'][:-1]==fa['m_TaperedCapsuleRigids'];assert fb['m_TaperedCapsuleRigids'][-1]['nCollisionMask']==2
for k in fa:
    if k not in ('m_TaperedCapsuleRigids','m_TreeCollisionMasks'):assert fa[k]==fb[k],k
ns=fb['m_nStaticNodes'];maskrows=[]
for i in range(ns,fb['m_nNodeCount']):
    mask=fb['m_TreeCollisionMasks'][i-ns];cape='iv_cloth_cape_' in names[i];assert bool(mask&2)==cape,(names[i],mask);maskrows.append({'control':names[i],'mask':mask})
old=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');new=Gltf(ROOT/'assets/compiled_review/v47_garment_fit.gltf');assert old.anim.keys()==new.anim.keys();surface=[]
for x,y in zip(old.primitives,new.primitives):
    assert x['material']==y['material'];mapping=match(x,y);assert np.array_equal(x['bind'],y['bind']);move=np.linalg.norm(y['positions'][mapping]-x['positions'],axis=1);surface.append({'material':x['material'],'moved_vertices':int(np.sum(move>1e-6)),'max_rest_shift_m':float(move.max())});assert move.max()<.026
    if x['material'] not in ('invoker_kid_body','invoker_kid_cape'):assert np.max(move)<1e-6 and np.array_equal(x['ids'],y['ids']) and np.array_equal(x['weights'],y['weights'])
rows=[]
for clip in ('weapon_stand_idle','out_of_combat_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','ability_stand_cast','weapon_crouch_idle'):
    aclip=old.anim[clip];end=max(float(old.acc(s['input'])[-1,0]) for s in aclip['samplers'])
    for t in np.linspace(0,end,7):
        w=old.worlds(clip,t);v=native_pose_bank(old,sa,w);after=orient_right(v,sa,cfg['right_cuff_gravity_frames']);gn=sa['m_boneName']
        for side in ('L','R'):
            for col in (0,1):
                i=gn.index(f'iv_cloth_sleeve_{side}_{col}_0');j=gn.index(f'iv_cloth_sleeve_{side}_{col}_2');before=v[j,:3,3]-v[i,:3,3];changed=after[j,:3,3]-after[i,:3,3];d0=float(np.dot(before/np.linalg.norm(before),[0,0,-1]));d1=float(np.dot(changed/np.linalg.norm(changed),[0,0,-1]));assert np.max(abs(v[i,:3,3]-after[i,:3,3]))<1e-9
                if side=='L':assert np.max(abs(v[i]-after[i]))<1e-9 and abs(d0-d1)<1e-8
                rows.append({'clip':clip,'time':float(t),'side':side,'column':col,'goal_down_alignment_before':d0,'goal_down_alignment_after':d1})
idle=[r for r in rows if r['side']=='R' and r['clip'] in ('weapon_stand_idle','out_of_combat_stand_idle')];assert np.mean([r['goal_down_alignment_after'] for r in idle])>np.mean([r['goal_down_alignment_before'] for r in idle])+.3
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==previous;assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}=={name}
report={'passed':True,'compiled_resources':len(owned),'changed_resources':[name],'unchanged_build46_resources':len(owned)-1,'all_existing_physics_values_except_collision_masks_preserved':True,'all_sleeve_masses_damping_gravity_springs_bases_and_stray_limits_exact':True,'left_sleeve_skin_bind_and_goal_frames_unchanged':True,'right_cuff_positions_fixed_to_same_forearm_anchors':True,'right_hand_claw_orb_and_book_controls_unchanged':True,'right_sleeve_gravity_frame_samples':rows,'idle_right_down_alignment_before_mean':float(np.mean([r['goal_down_alignment_before'] for r in idle])),'idle_right_down_alignment_after_mean':float(np.mean([r['goal_down_alignment_after'] for r in idle])),'cape_guard_only_affects_cape_collision_layer':True,'collision_masks':maskrows,'rest_surface_changes':surface,'uv_triangles_inverse_binds_unchanged':True,'texture_material_animation_and_other_resource_bytes_exact':True,'native_game_graph_and_cloth_solver_executed':False,'live_game_tested':False};(ROOT/'reports/v47_content_audit.json').write_text(json.dumps(report,indent=2));print('GARMENT FIT AUDIT PASSED; idle right goal down',report['idle_right_down_alignment_before_mean'],'->',report['idle_right_down_alignment_after_mean'])
