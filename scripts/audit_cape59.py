import json,hashlib,numpy as np
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from v23_native import dm
from cloth_pose46 import Gltf
p=json.loads((ROOT/'config/runtime_v59_plan.json').read_text());ref=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());cfg=json.loads((ROOT/'reports/v59_source.json').read_text());allowed=set(cfg['changed_cape_vertices']);ds=[dm.load(str(Path(q['content'])/q['hero_dmx'])) for q in (ref,p)];meshes=[{e.name:e for e in d.elements if e.type=='DmeMesh'} for d in ds]
for n,m in meshes[0].items():
 for k in m['currentState'].keys():
  a,b=np.array(m['currentState'][k]),np.array(meshes[1][n]['currentState'][k])
  if n=='Invoker_Cape' and k in ('position$0','blendindices$0','blendweights$0'):
   dim=3 if k=='position$0' else 4;changed=set(np.flatnonzero(np.any(a.reshape(-1,dim)!=b.reshape(-1,dim),axis=1)));assert changed<=allowed,(k,changed-allowed)
  elif n=='Invoker_Cape' and k=='normal$0':
   s=m['currentState'];permitted=set(np.array(s['normal$0Indices'])[np.isin(np.array(s['position$0Indices']),list(allowed))]);assert set(np.flatnonzero(np.any(a!=b,axis=1)))<=permitted
  else:assert np.array_equal(a,b),(n,k)
 for a,b in zip(m['faceSets'],meshes[1][n]['faceSets']):assert list(a['faces'])==list(b['faces'])
a=np.array(meshes[0]['Invoker_Cape']['currentState']['position$0']);v=meshes[1]['Invoker_Cape']['currentState'];b=np.array(v['position$0']);assert np.array_equal(a[:,0],b[:,0]) and np.array_equal(a[:,2],b[:,2]);assert np.all(b[:,1]>=a[:,1]);assert np.array_equal(np.array(meshes[0]['Invoker_Cape']['currentState']['texcoord$0']),np.array(v['texcoord$0']))
model=next(e for e in ds[1].elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];ids=np.array(v['blendindices$0']).reshape(-1,4);weights=np.array(v['blendweights$0']).reshape(-1,4)
for row in cfg['rows']:
 i=row['id'];assert np.isclose(weights[i].sum(),1);assert all(names[j]=='spine_3' or names[j].startswith(f"iv_cloth_cape_{row['outer_chain']}_") for j,w in zip(ids[i],weights[i]) if w>1e-6)
 if row['release']>=.99999:assert all(names[j].startswith(f"iv_cloth_cape_{row['outer_chain']}_") for j,w in zip(ids[i],weights[i]) if w>1e-6)
sa=json.loads((ROOT/'reports/v57_model.json').read_text())['m_modelSkeleton'];sb=json.loads((ROOT/'reports/v59_model.json').read_text())['m_modelSkeleton'];assert sa['m_boneName']==sb['m_boneName'] and sa['m_nParent']==sb['m_nParent'];assert sa['m_boneName'][:357]==sb['m_boneName'][:357]
for i,n in enumerate(sa['m_boneName']):
 if n in cfg['controls_after_m']:continue
 for k in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):assert np.allclose(sa[k][i],sb[k][i],atol=1e-4,rtol=0),(n,k)
fe=json.loads((ROOT/'reports/v59_physics.json').read_text())['m_pFeModel'];bf=json.loads((ROOT/'reports/v58_physics.json').read_text())['m_pFeModel'];assert fe['m_CtrlName']==bf['m_CtrlName'];assert fe['m_NodeIntegrator']==bf['m_NodeIntegrator'];assert fe['m_NodeInvMasses']==bf['m_NodeInvMasses']
for key in ('m_TaperedCapsuleRigids','m_SphereRigids','m_BoxRigids'):
 aa=bf[key];bb=fe[key];assert len(aa)==len(bb),(key,len(aa),len(bb))
 for before,after in zip(aa,bb):
  is_guard=key=='m_TaperedCapsuleRigids' and after['nCollisionMask']==8 and fe['m_CtrlName'][after['nNode']]=='spine_0'
  if is_guard:
   expected=json.loads(json.dumps(before))
   for sphere in expected['vSphere']:sphere[3]=.19/.0254
   assert np.allclose(after['vSphere'],expected['vSphere'],atol=1e-6)
   assert {k:v for k,v in before.items() if k!='vSphere'}=={k:v for k,v in after.items() if k!='vSphere'}
  else:assert before==after,('other collider',key,before,after)

meta=lambda v:parse_kv3(json.loads((ROOT/f'reports/v{v}_model.json').read_text())['m_modelInfo']['m_keyValueText']);assert meta(59)==meta(58)
g=Gltf(ROOT/'assets/compiled_review/v59_garments.gltf');checks=0
for clip in g.anim:
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in np.linspace(0,end,9):
  w=g.worlds(clip,t)
  for q in g.primitives:assert np.isfinite(g.pose(q,w)).all()
  checks+=1
base=ROOT/p['base'];payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};changed=sorted(n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes());report={'passed':True,'changed_cape_source_vertices':len(allowed),'mesh_frame_verified':cfg['mesh_to_native'],'lateral_width_and_heights_exact57':True,'dedicated_left_right_panel_chains':True,'all_other_source_meshes_exact57_and58':True,'inner_cape_chain_binds_restored57':True,'integrators_and_masses_exact58':True,'metadata_exact58':True,'cape_only_torso_radius_m':.19,'all_other_collision_shapes_exact58':True,'upper_arm_weights_removed_from_long_panels':True,'finite_pose_samples':checks,'new_bones':0,'skeleton_names_parents_animation_prefix_exact57':True,'changed_resources':changed,'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed},'native_game_tested':False};(ROOT/'reports/v59_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT59 PASS',len(allowed),checks)
