"""Recover both eye surface centers/normals from the actual head UV geometry."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];code=(ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0].replace('v27_','v28_');exec(code,globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply();head=native_pose('head');obj=next(o for o in meshes if any(s.material and s.material.name=='invoker_kid_head' for s in o.material_slots));ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles();uv=m.uv_layers.active.data;hits=[]
for flip in (False,True):
 found=[]
 for px,py in [(79,84),(77,83),(81,83),(78,86),(80,86)]:
  point=np.array([px/256,1-py/256 if flip else py/256])
  for tri in m.loop_triangles:
   if obj.material_slots[tri.material_index].material.name!='invoker_kid_head':continue
   u=np.array([list(uv[i].uv) for i in tri.loops]);M=np.column_stack([u[1]-u[0],u[2]-u[0]])
   if abs(np.linalg.det(M))<1e-10:continue
   v=np.linalg.solve(M,point-u[0]);w=np.array([1-v.sum(),*v])
   if min(w)<-1e-5:continue
   pos=sum((m.vertices[j].co*float(k) for j,k in zip(tri.vertices,w)),Vector());normal=sum((m.corner_normals[j].vector*float(k) for j,k in zip(tri.loops,w)),Vector());world=ev.matrix_world@pos;nworld=ev.matrix_world.to_quaternion()@normal;local=head.inverted()@world;nlocal=head.to_quaternion().inverted()@nworld;found.append({'point':list(local),'normal':list(nlocal.normalized()),'pixel':[px,py]})
 print('EYE_CANDIDATE',flip,len(found),found[:3],flush=True);hits.append({'flip_v':flip,'samples':found})
good=next(r['samples'] for r in hits if r['flip_v']);eye=Vector(np.mean([r['point'] for r in good],axis=0));normal=Vector(np.mean([r['normal'] for r in good],axis=0)).normalized();mirror=eye.copy();mirror.z*=-1
positions=[];normals=[]
for tri in m.loop_triangles:
 if obj.material_slots[tri.material_index].material.name!='invoker_kid_head':continue
 for vi,li in zip(tri.vertices,tri.loops):
  positions.append(head.inverted()@(ev.matrix_world@m.vertices[vi].co));normals.append(head.to_quaternion().inverted()@(ev.matrix_world.to_quaternion()@m.corner_normals[li].vector))
dist=np.linalg.norm(np.array(positions)-np.array(mirror),axis=1);ids=np.argsort(dist)[:6];opposite=Vector(np.mean([positions[i] for i in ids],axis=0));opnormal=Vector(np.mean([normals[i] for i in ids],axis=0)).normalized();right=(eye-opposite).normalized();f=(normal+opnormal).normalized();f=(f-right*f.dot(right)).normalized();up=f.cross(right).normalized();center=(eye+opposite)/2
result={'method':'UV barycentric eye surface and normals; opposite eye recovered from nearest mirrored mesh surface','eye_head_local_m':list(eye),'opposite_eye_head_local_m':list(opposite),'eye_center_head_local_m':list(center),'forward_head_local':list(f),'up_head_local':list(up),'right_head_local':list(right),'opposite_surface_distance_m':float(dist.min())}
(ROOT/'config/v29_eye_frame.json').write_text(json.dumps(result,indent=2));print('PAIRED_EYE_FRAME',result,flush=True)
ev.to_mesh_clear();(ROOT/'reports/v29_eye_uv_samples.json').write_text(json.dumps(hits,indent=2))
