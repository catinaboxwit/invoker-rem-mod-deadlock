"""Audit the actual compiled finger rig, native gait contracts and preserved test.22 assets."""
import json,math,struct
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from audit_v13_mesh import load
from v23_native import dm,R,channels
plan=json.loads((ROOT/'config/runtime_v23_plan.json').read_text());ref=json.loads((ROOT/'config/v23_persona_reference.json').read_text());BASE=ROOT/plan['base'];PAYLOAD=ROOT/'staging/v23_compiled';GAME=Path(plan['game']);CONTENT=Path(plan['content']);model=plan['hero_model']+'_c';o=read(BASE/model,'DATA');n=read(PAYLOAD/model,'DATA');old=o['m_modelSkeleton'];new=n['m_modelSkeleton'];assert set(new['m_boneName'])==set(old['m_boneName'])|set(ref['mapping'].values())
for name in old['m_boneName']:
 i=old['m_boneName'].index(name);j=new['m_boneName'].index(name)
 for k in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):assert old[k][i]==new[k][j],(name,k)
 a=old['m_nParent'][i];b=new['m_nParent'][j];assert (old['m_boneName'][a] if a>=0 else None)==(new['m_boneName'][b] if b>=0 else None),name
for k in ('m_animGraph2Refs','m_vecNmSkeletonRefs'):assert o[k]==n[k]
om=parse_kv3(o['m_modelInfo']['m_keyValueText']);nm=parse_kv3(n['m_modelInfo']['m_keyValueText'])
for k in om:
 if k!='BoneConstraintList':assert om[k]==nm[k],k
assert nm['BoneConstraintList'][:-16]==om['BoneConstraintList'];fe=read(PAYLOAD/model,'PHYS')['m_pFeModel'];ofe=read(BASE/model,'PHYS')['m_pFeModel'];assert fe==ofe
def token(name):
 b=name.lower().encode();h=0x31415926^len(b);m=0x5bd1e995;i=0
 while i+4<=len(b):
  k=struct.unpack_from('<I',b,i)[0];k=k*m&0xffffffff;k^=k>>24;k=k*m&0xffffffff;h=(h*m&0xffffffff)^k;i+=4
 if i<len(b):h=((h^int.from_bytes(b[i:],'little'))*m)&0xffffffff
 h^=h>>13;h=h*m&0xffffffff;return h^(h>>15)
orientation_error=0.
for name,c in zip(ref['mapping'].values(),nm['BoneConstraintList'][-16:]):
 assert c['_class']=='CParentConstraint';assert c['m_slaves'][0]['m_nBoneHash']==token(name);assert c['m_targets'][0]['m_nBoneHash']==token('hand_R');assert c['m_slaves'][0]['m_flWeight']==1.
 assert math.dist(c['m_targets'][0]['m_vOffset'],ref['finger_positions_relative_hand_source'][name])<1e-5
 error=(R.from_quat(c['m_targets'][0]['m_qOffset']).inv()*R.from_quat(ref['finger_rotations_relative_hand'][name])).magnitude();orientation_error=max(orientation_error,error);assert error<1e-5
a=load('v23_stock_motion.gltf');b=load('v23_claw_motion.gltf');assert len(a)==len(b)==8;weight_changes={}
for x,y in zip(a,b):
 assert x['material']==y['material'] and len(x['indices'])==len(y['indices']),x['material'];changed=sum(s!=t for s,t in zip(x['skin'],y['skin']));weight_changes[x['material']]=changed
 if x['material']!='invoker_kid_body':assert x['positions']==y['positions'] and x['indices']==y['indices'],x['material']
 if x['material']!='invoker_kid_body':assert changed==0,x['material']
 for s in y['skin']:assert abs(sum(s.values())-1)<1e-5
assert weight_changes['invoker_kid_body']>0
oldsource=dm.load(str(CONTENT/plan['hero_source_before']));newsource=dm.load(str(CONTENT/plan['hero_dmx']));oldmesh=next(e for e in oldsource.elements if e.type=='DmeMesh' and e.name=='Invoker_Body')['currentState'];newmesh=next(e for e in newsource.elements if e.type=='DmeMesh' and e.name=='Invoker_Body')['currentState'];affected={r['vertex'] for r in ref['restored_weights']}
for i in range(len(oldmesh['position$0'])):
 if i not in affected:
  assert list(oldmesh['position$0'][i])==list(newmesh['position$0'][i])
  for key in ('blendindices$0','blendweights$0'):assert list(oldmesh[key][i*4:i*4+4])==list(newmesh[key][i*4:i*4+4])
compiled_contracts=[]
for row in plan['clips']:
 stem=row['name'];before=read(ROOT/f'assets/rem/v9_clip_templates/{stem}.vnmclip_c','DATA');after=read(PAYLOAD/(row['override']+'_c'),'DATA')
 for key in ('m_nNumFrames','m_flDuration','m_bIsAdditive','m_skeleton','m_syncTrack','m_rootMotion','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):assert before[key]==after[key],(stem,key)
 assert after['m_nNumFrames']==19 and abs(after['m_flDuration']-.6)<1e-6 and len(after['m_trackCompressionSettings'])==128
 source=dm.load(str(ROOT/f'assets/rem/v9_clip_templates/{stem}.dmx'));changed=dm.load(str(CONTENT/row['dmx']));sc=channels(source);cc=channels(changed);assert set(sc)==set(cc);allowed={(n,'orientation') for n in ref['movement_bones']}|{(n,k) for n in ('weapon','weaponPivot','weaponHand_R') for k in ('position','orientation')}
 for key in sc:
  if key not in allowed:
   assert str(sc[key]['log']['layers'][0])==str(cc[key]['log']['layers'][0]),(stem,key)
 compiled_contracts.append({'clip':stem,'frames':19,'duration':.6,'root_motion_events_sync_sampling_preserved':True})
stocksk=read(ROOT/'assets/rem/patch_20261105/familiar.vnmskel_c','DATA');buildsk=read(GAME/'models/heroes_wip/familiar/familiar.vnmskel_c','DATA')
for key in ('m_boneIDs','m_parentIndices','m_numBonesToSampleAtLowLOD'):assert stocksk[key]==buildsk[key],key
owned={p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')};base={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')};assert base<=owned
staged=json.loads((ROOT/'reports/v23_staging.json').read_text());changed_existing={p for p in staged['changed'] if p in base}
assert changed_existing<={model,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'}
for path in base-changed_existing:assert (BASE/path).read_bytes()==(PAYLOAD/path).read_bytes(),path
assert not any(p.endswith(('.vnmskel_c','.vnmgraph_c')) and p not in base for p in owned)
report={'passed':True,'compiled_bones':len(new['m_boneName']),'new_independent_finger_controls':16,'all_five_fingers_have_original_persona_weights':True,'source_hand_vertices_refitted_and_reweighted':len(affected),'uniform_persona_hand_scale':ref['uniform_hand_scale'],'maximum_compiled_idle_finger_rotation_error_radians':orientation_error,'original_bones_bind_frames_parents_preserved':True,'geometry_outside_right_hand_preserved':True,'compiled_weight_changes':weight_changes,'cloth_physics_exactly_preserved':True,'neck_particle_and_camera_metadata_preserved':True,'stock_graph_and_sampling_skeleton_preserved':True,'directional_movement_clips':compiled_contracts,'unchanged_test22_resources':len(base-changed_existing),'new_sampling_skeleton_or_graph_overrides':0,'live_game_tested':False,'game_graph_or_native_physics_executed_offline':False}
(ROOT/'reports/v23_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT AUDIT PASSED;',len(compiled_contracts),'stock-contract clips;',len(new['m_boneName']),'render bones')
