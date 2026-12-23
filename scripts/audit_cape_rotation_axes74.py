"""Check whether cape angle edits introduced a rotation around forward/up axes."""
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from v23_native import dm
versions=(60,61,63,69,72,73,74)
plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in versions}
docs={v:dm.load(str(Path(p['content'])/p['hero_dmx'])) for v,p in plans.items()}
meshes={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in docs.items()}
parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components']
points={v:np.array(meshes[v]['PersonaCape60_Main']['currentState']['position$0']) for v in versions}
ids=np.array(parts[1]['ids']+parts[2]['ids']);before=points[60];pivot=before[ids][before[ids,2]>=before[ids,2].max()-.001/.0254].mean(0)
R=Rotation.from_euler('y',35,degrees=True).as_matrix();expected=(before[ids]-pivot)@R.T+pivot
error61=float(np.max(np.linalg.norm(expected-points[61][ids],axis=1))*.0254)
assert error61<2e-6
allids=np.array([i for part in parts for i in part['ids']])
lateral_error69=float(np.max(abs(points[69][allids,1]-points[63][allids,1]))*.0254)
assert lateral_error69<1e-7
assert np.array_equal(points[72],points[69])
# Length correction is a symmetric axial stretch (polar rotation identity).
matrices=json.loads((ROOT/'reports/build73/authoring.json').read_text())['part_matrices'];stretch_angles=[]
for key,matrix in matrices.items():
 linear=np.array(matrix)[:3,:3];u,_,vt=np.linalg.svd(linear);angle=float(np.rad2deg(np.linalg.norm(Rotation.from_matrix(u@vt).as_rotvec())));assert angle<1e-10;stretch_angles.append({'component':int(key),'added_rigid_rotation_deg':angle})
# Saved-layout operation adds only bind-space position offsets, with no bone rotation.
unchanged_transforms=0
base={ (e.type,e.name):e for e in docs[60].elements if e.type in ('DmeDag','DmeJoint') and 'transform' in e }
for element in docs[74].elements:
 key=(element.type,element.name)
 if key not in base or 'transform' not in element:continue
 a,b=base[key]['transform'],element['transform']
 assert np.array_equal(np.array(a['orientation']),np.array(b['orientation'])),key
 unchanged_transforms+=1
report={'passed':True,'default_reference_build':60,'latest_build':74,'native_axes':{'x':'forward/back','y':'left/right','z':'up/down'},'editor_axes':{'x':'left/right (native Y)','y':'up/down (native Z)','z':'backward/forward (negative native X)'},'build61_rotation':{'axis_native':'Y','angle_deg':35,'max_reconstruction_error_m':error61,'side_coordinate_change_m':float(np.max(abs(points[61][ids,1]-before[ids,1]))*.0254)},'build63_to69_max_side_coordinate_change_m':lateral_error69,'build69_to72_long_geometry_exact':True,'build73_stretch_polar_rotations':stretch_angles,'existing_dag_and_joint_rotations_match_default':unchanged_transforms,'later_operations':'72 rebinds short idle silhouette, flattens its top in native X, then translates;73 applies symmetric length scaling;74 applies inverse-idle translation offsets. None authors an additional Euler X/Z cape rotation.','conclusion':'Angle edits rotate about the lateral axis, which swings tips toward/away from the body. No mistaken forward-axis roll or vertical-axis turn was found in the angle changes. In editor axis names the intended pitch IS X; editor Z is forward/back and would roll the cape sideways.','mod_changed':False}
(ROOT/'reports/cape_rotation_axes74.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
