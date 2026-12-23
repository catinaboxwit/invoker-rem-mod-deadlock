"""Validate smoother mesh, one-way layer masks and source-fitted capelet guards."""
import json
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from v23_native import dm
lengths={}
for v in (78,79,80):
 p=json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text());d=dm.load(str(Path(p['content'])/p['hero_dmx']));mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='DetachedShort72');s=mesh['currentState'];pi=np.array(s['position$0Indices']);tri=pi[np.array([i for fs in mesh['faceSets'] for i in fs['faces'] if i>=0]).reshape(-1,3)];pos=np.array(s['position$0']);edges=np.unique(np.sort(np.r_[tri[:,[0,1]],tri[:,[1,2]],tri[:,[0,2]]],axis=1),axis=0);lengths[v]=np.linalg.norm(pos[edges[:,0]]-pos[edges[:,1]],axis=1)
stats={}
for v in (79,80):
 ratio=lengths[v]/np.maximum(lengths[78],1e-8);stats[v]={'edge_ratio_p50_p95_p99_max':np.quantile(ratio,[.5,.95,.99,1]).tolist(),'edges_over_1_5x':int(sum(ratio>1.50001))}
fit=json.loads((ROOT/'reports/build80/layer_fit.json').read_text());plane=dict(fit['flat_short_plane']);plane['anchor_z_m']-=.02;state=mesh['currentState'];ids=np.load(ROOT/'reports/build80/layer_fit.npz')['short_ids'];sp=np.array(state['position$0'])[ids]*.0254;plane_error=float(abs(sp[:,0]-plane['anchor_x_m']-plane['slope_x_per_z']*(sp[:,2]-plane['anchor_z_m'])).max());assert plane_error<1e-7,plane_error
triangles=np.array(state['position$0'])[tri]*.0254;areas=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1);assert (areas>1e-10).all()
p=json.loads((ROOT/'config/runtime_v80_plan.json').read_text());q=dm.load(str(Path(p['content'])/'models/invoker_rem/personacape60/proxy_4.dmx'));qp=np.array(next(e for e in q.elements if e.type=='DmeMesh')['currentState']['position$0'])[10:26]*.0254;cage_error=float(abs(qp[:,0]-plane['anchor_x_m']-plane['slope_x_per_z']*(qp[:,2]-plane['anchor_z_m'])).max());assert cage_error<1e-7
author=json.loads((ROOT/'reports/build80/authoring.json').read_text());guards=author['guards'];capelet=[g for g in guards if g['name'].startswith('capelet80_')];assert capelet
for g in guards:assert bool(g['mask']&32)==g['name'].startswith('capelet80_')
fe=json.loads((ROOT/'reports/v80_physics.json').read_text())['m_pFeModel'];old=json.loads((ROOT/'reports/v78_physics.json').read_text())['m_pFeModel'];caps=fe['m_TaperedCapsuleRigids'][len(old['m_TaperedCapsuleRigids']):];assert len(caps)==len(guards)
for g,c in zip(guards,caps):
 s=g['source_shape'];assert np.allclose(c['vSphere'],[s['point0']+[s['radius0']],s['point1']+[s['radius1']]],atol=5e-5,rtol=0);assert c['nCollisionMask']==g['mask'] and fe['m_CtrlName'][c['nNode']]=='spine_3'
rest=json.loads((ROOT/'reports/build80/guard_rest_clearance.json').read_text());assert not rest['initial_separator_penetrations'] and rest['minimum_clearance_cm']>=.49
shirt=json.loads((ROOT/'reports/build80/upper_back_clearance.json').read_text());assert all(r['penetrating']==0 for r in shirt['rows'])
report={'short_mesh_flat_plane_error_m':plane_error,'short_cage_flat_plane_error_m':cage_error,'short_degenerate_triangles':0,'short_mesh_strain_vs78':stats,'capelet_guard_count':len(capelet),'interlayer_guard_count':len(guards)-len(capelet),'short_excluded_from_interlayer_masks':True,'compiled_guard_frames_masks_verified':True,'initial_separator_penetrations':0,'initial_guard_clearance_min_cm':rest['minimum_clearance_cm'],'shirt_upper_back':shirt,'native_physics_simulated':False};(ROOT/'reports/build80/guard_changes_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='shirt_upper_back'},indent=2))
