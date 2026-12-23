"""Check layer geometry, masks, protected content and exported poses."""
import json,copy
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from cape_support75 import constrained_worlds
from fit_layer_order79 import source_layers,intersections
plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (78,80)};docs={v:dm.load(str(Path(p['content'])/p['hero_dmx'])) for v,p in plans.items()};meshes={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in docs.items()};fit=np.load(ROOT/'reports/build80/layer_fit.npz');layers=source_layers();allowed={v['mesh']:k for k,v in layers.items()}
for name,old in meshes[78].items():
 new=meshes[80][name]
 for key in old['currentState']:
  if name in allowed and key in ('position$0','normal$0'):continue
  assert np.array_equal(np.asarray(old['currentState'][key]),np.asarray(new['currentState'][key])),(name,key)
 for a,b in zip(old['faceSets'],new['faceSets']):assert list(a['faces'])==list(b['faces'])
 for a,b in zip(old.get('deltaStates',[]),new.get('deltaStates',[])):
  assert a.name==b.name
  for key in a:assert np.array_equal(np.asarray(a[key]),np.asarray(b[key])),(name,a.name,key)
 if name in allowed:
  label=allowed[name];a=np.array(old['currentState']['position$0']);b=np.array(new['currentState']['position$0']);assert np.array_equal(a[:,1],b[:,1]);dz=np.zeros(len(a));dz[fit[label+'_ids']]=-.02/.0254 if label=='short' else 0;assert np.allclose(b[:,2]-a[:,2],dz,atol=2e-6);expected=np.zeros(len(a));expected[fit[label+'_ids']]=fit[label+'_offset_m'];assert np.allclose((b-a)[:,0]*.0254,expected,atol=1e-7)
for label,layer in layers.items():
 layer['positions']=np.array(meshes[80][layer['mesh']]['currentState']['position$0'])*.0254;layer['triangles']=layer['positions'][layer['faces']];layer['tri_variables']=layer['faces']
gaps={f'{i}_to_{o}':[] for i,o in [('short','long'),('long','ribbon'),('short','ribbon')]}
for y in np.arange(-.50,.501,.01):
 for z in np.arange(.20,.931,.01):
  hits={k:intersections(v['triangles'],v['tri_variables'],np.array([y,z])) for k,v in layers.items()}
  for i,o in [('short','long'),('long','ribbon'),('short','ribbon')]:
   if hits[i] and hits[o]:gaps[f'{i}_to_{o}'].append(min(a for a,c in hits[i])-max(a for a,c in hits[o]))
stats={k:{'samples':len(v),'minimum_cm':min(v)*100,'reversed_samples':int((np.array(v)<-1e-5).sum())} for k,v in gaps.items()};print('LAYER_GAPS79',stats,flush=True)
assert all(v['reversed_samples']==0 for v in stats.values()),stats
pa,pb=[json.loads((ROOT/f'reports/v{v}_physics.json').read_text())['m_pFeModel'] for v in (78,80)];static=pb['m_nStaticNodes'];leaves=pb['m_nNodeCount']-static
assert len(pb['m_BoxRigids'])==len(pa['m_BoxRigids'])-7
guards=json.loads((ROOT/'reports/build80/authoring.json').read_text())['guards'];assert len(pb['m_TaperedCapsuleRigids'])==len(pa['m_TaperedCapsuleRigids'])+len(guards)
for n,mask in zip(pb['m_CtrlName'][static:pb['m_nNodeCount']],pb['m_TreeCollisionMasks'][:leaves]):assert bool(mask&128)==n.startswith('$cloth_m0p'),(n,mask)
for guard,cap in zip(guards,pb['m_TaperedCapsuleRigids'][len(pa['m_TaperedCapsuleRigids']):]):assert cap['nCollisionMask']==guard['mask'] and pb['m_CtrlName'][cap['nNode']]=='spine_3'
for i,row in enumerate(pb['m_TreeChildren']):assert pb['m_TreeCollisionMasks'][leaves+i]==pb['m_TreeCollisionMasks'][row['nChild'][0]]|pb['m_TreeCollisionMasks'][row['nChild'][1]]
g=Gltf(ROOT/'assets/compiled_review/v80_garments.gltf');checks=0
for clip in g.anim:
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for time in np.linspace(0,end,9):
  world=constrained_worlds(g,clip,float(time))
  for part in g.primitives:assert np.isfinite(g.pose(part,world)).all()
  checks+=1
staging=json.loads((ROOT/'reports/v80_staging.json').read_text());report={**staging,'passed':True,'base_build':78,'shirt_source_and_morphs_exact78':True,'uv_topology_weights_unchanged':True,'depth_only_cape_changes':True,'layer_order_dense_grid':stats,'separator_capsules':len(guards),'finite_skeletal_poses':checks,'native_cloth_executed':False}
(ROOT/'reports/v80_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDITED79',checks,'poses',flush=True)
