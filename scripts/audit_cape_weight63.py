"""Validate changed native cape behavior and unchanged rendered geometry."""
import json,hashlib
import numpy as np
from runtime_common import ROOT
from cloth_pose46 import Gltf
from surface_match47 import match

stage=json.loads((ROOT/'reports/v63_staging.json').read_text())
author=json.loads((ROOT/'reports/build63/authoring.json').read_text())
a,b=[json.loads((ROOT/f'reports/v{v}_physics.json').read_text())['m_pFeModel'] for v in (62,63)]
assert a['m_CtrlName']==b['m_CtrlName']
prior=json.loads((ROOT/'reports/v61_physics.json').read_text())['m_pFeModel']
long_count=0;inner_count=0;mass_ratios=[]
for i,n in enumerate(a['m_CtrlName']):
 if n.startswith('$cloth_m1p') and i>=b['m_nStaticNodes']:
  slot=int(n.split('p')[-1]);it=b['m_NodeIntegrator'][i]
  if 10<=slot<26:
   old_it=prior['m_NodeIntegrator'][prior['m_CtrlName'].index(n)]
   assert all(abs(it[k]-val)<2e-5 for k,val in old_it.items()),(n,it,old_it)
   assert abs(a['m_NodeInvMasses'][i]-b['m_NodeInvMasses'][i])<2e-5
   inner_count+=1
  else:
   assert all(abs(it[k]-val)<2e-5 for k,val in a['m_NodeIntegrator'][i].items()),n
   ratio=a['m_NodeInvMasses'][i]/b['m_NodeInvMasses'][i];mass_ratios.append(ratio)
   assert abs(ratio-1.6)<.001,(n,ratio)
   long_count+=1
  assert i in b['m_WorldCollisionNodes']
 else:
  assert a['m_NodeIntegrator'][i]==b['m_NodeIntegrator'][i],n
  assert a['m_NodeInvMasses'][i]==b['m_NodeInvMasses'][i],n
assert long_count==16 and inner_count==12
assert a['m_WorldCollisionNodes']==b['m_WorldCollisionNodes']
assert a['m_InitPose']==b['m_InitPose']
assert a['m_TaperedCapsuleRigids']==b['m_TaperedCapsuleRigids']
assert len(b['m_BoxRigids'])==1 and b['m_BoxRigids'][0]['nCollisionMask']==15
box=dict(b['m_BoxRigids'][0]);box['nCollisionMask']=15;assert box==a['m_BoxRigids'][0]
for k in ['m_Rods','m_SourceElems','m_CtrlSoftOffsets','m_FitMatrices']:assert len(a[k])==len(b[k])
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (62,63)]
assert set(ga.anim)==set(gb.anim);pairs=[]
for p,q in zip(ga.primitives,gb.primitives):
 assert p['material']==q['material'];ix=match(p,q)
 for k in ['positions','ids','weights','uv']:assert np.array_equal(p[k],q[k][ix]),k
 pairs.append((p,q,ix))
samples=0;err=0.
for clip in ga.anim:
 end=max(float(ga.acc(s['input'])[-1,0]) for s in ga.anim[clip]['samplers'])
 for t in np.linspace(0,end,9):
  wa,wb=ga.worlds(clip,t),gb.worlds(clip,t)
  for p,q,ix in pairs:
   pa,pb=ga.pose(p,wa),gb.pose(q,wb)[ix];assert np.isfinite(pb).all();err=max(err,float(np.max(np.linalg.norm(pa-pb,axis=1))))
  samples+=1
assert err<1e-6
report={'passed':True,'base_build':62,'changed_resources':stage['changed_resources'],'added_resources':[],'payload_hashes':stage['payload_hashes'],'inner_moving_points_restored61':inner_count,'long_moving_points_mass_scaled':long_count,'mass_ratio_min':min(mass_ratios),'mass_ratio_max':max(mass_ratios),'ground_collision_nodes':28,'flat_floor_mask':15,'flat_floor_root_relative_not_terrain':True,'render_geometry_uv_weights_exact62':True,'finite_pose_samples':samples,'maximum_raw_pose_difference_m':err,'native_game_tested':False}
(ROOT/'reports/v63_content_audit.json').write_text(json.dumps(report,indent=2))
visual=json.loads((ROOT/'reports/v61_visual_review.json').read_text());visual['payload_hashes']=stage['payload_hashes'];visual['review_scope']='Build61 images apply to identical Build63 raw geometry/poses; native droop and floor collision NOT visually verified';visual['native_cloth_simulated']=False;visual['human_inspected_views_from_build']=61
(ROOT/'reports/v63_visual_review.json').write_text(json.dumps(visual,indent=2))
print('AUDIT62 PASS',samples,'unchanged raw poses;28 cape nodes gravity/goals/ground flags checked')
