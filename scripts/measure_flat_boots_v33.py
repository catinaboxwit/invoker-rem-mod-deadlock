"""Measure a rigid foot flattening at the existing toe contact, without scaling."""
import bpy,json,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
ROOT=Path(__file__).resolve().parents[1];exec((ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0].replace('v27_','v30_'),globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply();post=json.loads((ROOT/'config/v32_posture.json').read_text());body=next(o for o in meshes if any(s.material and s.material.name=='invoker_kid_body' for s in o.material_slots));rows={}
for side in ('L','R'):
 groups={g.index for g in body.vertex_groups if g.name in ('ankle_'+side,'ball_'+side)};ids=[v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in groups)>.8];ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();points=np.array([list(ev.matrix_world@m.vertices[i].co) for i in ids]);ev.to_mesh_clear();ankle=np.array(native_pose('ankle_'+side));toe=np.array(native_pose('ball_'+side))[:3,3];oldrot=R.from_matrix(ankle[:3,:3]);desired=oldrot*R.from_quat(post['legs'][side]['ankle_rotation_offset']);delta=desired*oldrot.inv();flat=delta.apply(points-toe)+toe;clearance=.005-float(flat[:,2].min());rows[side]={'ankle_rotation_offset':post['legs'][side]['ankle_rotation_offset'],'toe_clearance_m':clearance,'toe_clearance_source':clearance/.0254,'foot_vertices':len(ids),'rigid_flattening_minimum_height_before_clearance_m':float(flat[:,2].min()),'no_mesh_or_bone_scaling':True};print('RIGID FOOT',side,rows[side],flush=True)
(ROOT/'config/v33_foot_reference.json').write_text(json.dumps(rows,indent=2))
