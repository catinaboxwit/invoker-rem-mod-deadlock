"""Fit the three torso guards to bounded central rear-shirt samples."""
import json
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from cloth_pose46 import Gltf
from garment_frames47 import bind_world,native_pose_bank
g=Gltf(ROOT/'assets/compiled_review/v60_garments.gltf');s=json.loads((ROOT/'reports/v60_model.json').read_text())['m_modelSkeleton']
f=json.loads((ROOT/'reports/v60_physics.json').read_text())['m_pFeModel'];body=next(p for p in g.primitives if p['material']=='invoker_kid_body')
root=s['m_boneName'].index('root_motion');native_rest=bind_world(s);A=native_rest[root]@np.linalg.inv(g.rest[g.names['root_motion']])
rest=(A@np.c_[body['positions'],np.ones(len(body['positions']))].T).T[:,:3]
caps=[{**c,'bone':f['m_CtrlName'][c['nNode']]} for c in f['m_TaperedCapsuleRigids'] if c['nCollisionMask']==8]
basis_path=ROOT/'reports/build60/clearance_fit_basis.json'
if basis_path.exists():caps=json.loads(basis_path.read_text())
else:basis_path.write_text(json.dumps(caps,indent=2))
selections=[]
for c in caps:
 bone=c['bone'];ni=s['m_boneName'].index(bone);ends=(native_rest[ni]@np.c_[np.array(c['vSphere'])[:,:3]*.0254,np.ones(2)].T).T[:,:3];mid=ends.mean(0)
 ids=np.flatnonzero((abs(rest[:,1]-mid[1])<.10)&(abs(rest[:,2]-mid[2])<.055))
 assert len(ids)>5,(bone,len(ids));selections.append(ids)
rows=[]
for c,ids in zip(caps,selections):
 bone=c['bone'];ni=s['m_boneName'].index(bone);banks={float(v):[] for v in np.linspace(-.05,.05,41)}
 for clip in ['weapon_stand_idle','weapon_run_s','weapon_run_n','weapon_crouch_idle','ability_stand_cast','melee_quick_1']:
  end=max(float(g.acc(x['input'])[-1,0]) for x in g.anim[clip]['samplers'])
  for t in np.linspace(0,end,5):
   w=g.worlds(clip,t);pose=native_pose_bank(g,s,w);points=(A@np.c_[g.pose(body,w)[ids],np.ones(len(ids))].T).T[:,:3]
   base_ends=(pose[ni]@np.c_[np.array(c['vSphere'])[:,:3]*.0254,np.ones(2)].T).T[:,:3]
   for offset,bank in banks.items():
    local_shift=native_rest[ni,:3,:3].T@np.array([offset,0,0]);shift=pose[ni,:3,:3]@local_shift;ends=base_ends+shift
    axis=ends[1]-ends[0];u=np.clip((points-ends[0])@axis/(axis@axis),0,1)
    bank.extend(np.linalg.norm(points-ends[0]-u[:,None]*axis,axis=1).tolist())
 offset=min(banks,key=lambda v:float(np.quantile(banks[v],.99)));bank=banks[offset];radius=float(np.quantile(bank,.99)+.008)
 rows.append({'bone':bone,'vertices':len(ids),'source_vertex_ids':ids.tolist(),'measurements':len(bank),
  'original_radius_m':c['vSphere'][0][3]*.0254,'p50_p95_p99_max_m':np.quantile(bank,[.5,.95,.99,1]).tolist(),'fitted_radius_m':radius,
  'native_rest_x_shift_m':offset,'parent_local_shift_source_units':(native_rest[ni,:3,:3].T@np.array([offset,0,0])/.0254).tolist()})
settings={'capsule_radii_source_units':{r['bone']:r['fitted_radius_m']/.0254 for r in rows},
 'capsule_parent_local_shifts_source_units':{r['bone']:r['parent_local_shift_source_units'] for r in rows},'rest_clearance_m':.008,
 'fit_basis':'Fixed central front/back shirt patches within 10cm lateral / 5.5cm vertical of each rest capsule center; 30 raw skeletal poses. Fore-aft center optimized within 5cm. Not a cloth simulation.',
 'measurements':rows}
(ROOT/'config/v60_clearance_fit.json').write_text(json.dumps(settings,indent=2));print(json.dumps(rows,indent=2))
