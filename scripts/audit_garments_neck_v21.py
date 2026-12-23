"""Audit actual compiled skin, physics and neck constraints against test.20."""
import collections,json,math,struct
from pathlib import Path
from runtime_common import ROOT,parse_kv3,walk
from inspect_secondary_motion import read
from audit_v13_mesh import load
plan=json.loads((ROOT/'config/runtime_v21_plan.json').read_text());PAYLOAD=ROOT/'staging/v21_compiled';BASE=ROOT/plan['base'];model=plan['hero_model']+'_c'
old=read(BASE/model,'DATA');new=read(PAYLOAD/model,'DATA');os=old['m_modelSkeleton'];ns=new['m_modelSkeleton'];auth=json.loads((ROOT/'config/v21_garment_authoring.json').read_text());dyn=json.loads((ROOT/'config/v21_garment_dynamics.json').read_text())
assert set(ns['m_boneName'])==set(os['m_boneName'])|set(auth['mapping'].values())
for name in os['m_boneName']:
 i=os['m_boneName'].index(name);j=ns['m_boneName'].index(name)
 for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):assert os[key][i]==ns[key][j],(name,key)
 op=os['m_nParent'][i];np=ns['m_nParent'][j];assert (os['m_boneName'][op] if op>=0 else None)==(ns['m_boneName'][np] if np>=0 else None),name
for key in ('m_animGraph2Refs','m_vecNmSkeletonRefs'):assert new[key]==old[key],key
oldmeta=parse_kv3(old['m_modelInfo']['m_keyValueText']);meta=parse_kv3(new['m_modelInfo']['m_keyValueText'])
for key in oldmeta:
 if key!='BoneConstraintList':assert meta[key]==oldmeta[key],key
oldphys=read(BASE/model,'PHYS')['m_pFeModel'];fe=read(PAYLOAD/model,'PHYS')['m_pFeModel'];names=fe['m_CtrlName'];on=oldphys['m_CtrlName']
assert len(names)==len(set(names))
for name in on:
 if not any(t in name for t in ('iv_cloth_cape_','iv_cloth_sleeve_')):continue
 i=on.index(name);j=names.index(name)
 for key in ('m_NodeInvMasses','m_NodeIntegrator'):assert oldphys[key][i]==fe[key][j],(name,key)
 assert (i<oldphys['m_nStaticNodes'])==(j<fe['m_nStaticNodes']),name
 assert (i<oldphys['m_nRotLockStaticNodes'])==(j<fe['m_nRotLockStaticNodes']),name
frames={r['nNode']:r for r in fe['m_NodeBases']};new_dynamic={r['joint_name'] for c in dyn['chains'] for r in c['joints'] if r['simulate']}
for name in new_dynamic:
 i=names.index(name);assert i>=fe['m_nRotLockStaticNodes'] and i in frames,name
 frame=frames[i];supports={frame[k] for k in ('nNodeX0','nNodeX1','nNodeY0','nNodeY1')}
 assert any(fe['m_NodeInvMasses'][j]>0 for j in supports),name
 assert all(math.isfinite(v) for v in frame['qAdjust']),name
# Verify actual serialized point constraints and the weighted blend contract.
points=[n for n in walk(meta) if n.get('_class')=='CPointConstraint'];assert len(points)==2
assert sorted(round(n['m_slaves'][0]['m_flWeight'],2) for n in points)==[.25,.55]
head=next(n for n in points if abs(n['m_slaves'][0]['m_flWeight']-.55)<1e-6)
assert max(abs(a-b) for a,b in zip(head['m_targets'][0]['m_vOffset'],dyn['neck_constraints'][1]['children'][1]['relative_origin']))<1e-5
before=load('v18_book_hero.gltf');after=load('v21_garments_neck.gltf');assert len(before)==len(after)==9
errors={};counts={};weighted=set()
for a,b in zip(before,after):
 assert a['material']==b['material'] and len(a['positions'])==len(b['positions'])
 assert a['indices']==b['indices'],a['material']
 error=max(math.dist(p,q) for p,q in zip(a['positions'],b['positions']));assert error<1e-6,(a['material'],error);errors[a['material']]=error
 changed=sum(x!=y for x,y in zip(a['skin'],b['skin']));counts[a['material']]=changed
 if a['material'] not in ('invoker_kid_cape','invoker_kid_hair'):assert a['skin']==b['skin'],a['material']
 for x,y in zip(a['skin'],b['skin']):
  if x!=y:assert any(n in auth['mapping'].values() for n in y),b['material']
  assert abs(sum(y.values())-1)<1e-5
  weighted.update(n for n in y if n.startswith('iv_cloth_dota_'))
assert weighted==set(auth['mapping'].values()),weighted
changed=[p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c') if p.read_bytes()!=(BASE/p.relative_to(PAYLOAD)).read_bytes()]
assert changed==[model],changed
assert len(list(PAYLOAD.rglob('*_c')))==2094
report={'passed':True,'original_bones_preserved':len(os['m_boneName']),'new_garment_bones':len(auth['mapping']),'compiled_bone_count':len(ns['m_boneName']),
 'original_bone_rest_frames_and_parents_preserved':True,'stock_sampling_and_graph_refs_preserved':True,'new_native_cloth_chains':len(dyn['chains']),
 'new_dynamic_render_controls':len(new_dynamic),'new_dynamic_controls_have_rotation_frames_and_massive_supports':True,'no_duplicate_physics_controls':True,
 'physics_nodes':fe['m_nNodeCount'],'physics_rotation_frames':len(fe['m_NodeBases']),'old_cape_sleeve_masses_integrators_anchor_flags_preserved':True,
 'compiled_mesh_vertex_errors_m':errors,'changed_weight_vertices_by_material':counts,'body_head_sleeves_orbs_book_skin_preserved':True,
 'two_neck_point_constraints_serialized':True,'head_translation_blend':.55,'neck_translation_blend':.25,
 'head_target_offset_ratio':dyn['head_target_offset_ratio'],'predicted_bind_vertical_neck_m':dyn['predicted_bind_vertical_neck_m'],
 'changed_resources':changed,'all_1973_voice_resources_preserved':True,'all_other_test20_resources_preserved':True,'native_physics_executed':False,'live_game_tested':False}
(ROOT/'reports/v21_content_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
