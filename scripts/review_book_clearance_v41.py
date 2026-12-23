"""Compiled book surface/strap checks and reconstructed state-driven orb layout."""
import bpy,json,math,sys
from collections import Counter
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0].replace('v27_','v41_').replace('v41_open_book.gltf','v41_review_book.gltf'),globals())
# Match the native first-quaternion sign alignment, including rotations beyond
# 180 degrees. scipy.as_rotvec() alone always chooses the shortest branch.
q=samples[:,:,4:8].copy();q*=np.where(np.sum(q*q[0],axis=2)<0,-1.,1.)[:,:,None];ql=np.linalg.norm(q[:,:,:3],axis=2);rotvecs=q[:,:,:3]*np.divide(2*np.arctan2(ql,q[:,:,3]),ql,out=np.zeros_like(ql),where=ql>1e-8)[:,:,None]
dyn=json.loads((ROOT/'config/v41_garment_dynamics.json').read_text());ref=json.loads((ROOT/'config/v41_reading_reference.json').read_text());metadata=parse_kv3(data['m_modelInfo']['m_keyValueText']);state=next(c for c in metadata['BoneConstraintList'] if c.get('m_name')=='persona_reading_orbs36');stpoints=np.array([s['m_inputValue'] for s in state['m_inputList']]);stinv=np.linalg.inv(np.linalg.norm(stpoints[:,None]-stpoints[None,:],axis=2));stvalues=np.array([s['m_outputTransformList'][0][:3] for s in state['m_inputList']]);apply_book=apply
def apply36():
 z,w=apply_book();value=(native_pose('tail_7').inverted()@native_pose('tail_8')).translation/.0254;sw=stinv@np.linalg.norm(stpoints-np.array(value),axis=1);offset=sw@stvalues;m=Matrix.Translation(Vector(offset)*.0254);put('iv_orb36_state',native_pose('head')@m);return z,w,float(np.linalg.norm(offset))
materials=[s.material.name if s.material else '' for s in book.material_slots];corefaces=[tuple(p.vertices) for p in book.data.polygons if materials[p.material_index]=='invoker_kid_book'];bandgroups={g.index for g in book.vertex_groups if g.name.startswith(('iv_book27_','iv_strap36_','iv_band36_'))};bandids={v.index for v in book.data.vertices if sum(g.weight for g in v.groups if g.group in bandgroups)>.5};bandfaces=[tuple(p.vertices) for p in book.data.polygons if materials[p.material_index]=='case_straps22' and all(i in bandids for i in p.vertices)];used=sorted({i for f in bandfaces for i in f});records=[]
def evaluate(clip,frame):
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);z,ww,u=apply36();ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();vertices=[ev.matrix_world@v.co for v in m.vertices];ev.to_mesh_clear();coretree=BVHTree.FromPolygons(vertices,corefaces,all_triangles=True);bandtree=BVHTree.FromPolygons(vertices,bandfaces,all_triangles=True);overlaps=bandtree.overlap(coretree);distance=min(coretree.find_nearest(vertices[i])[3] for i in used);collided=sorted({i for i,j in overlaps});counts=Counter();
 for i in collided:
  owner=Counter()
  for vi in bandfaces[i]:
   for group in book.data.vertices[vi].groups:owner[book.vertex_groups[group.group].name]+=group.weight
  counts[owner.most_common(1)[0][0]]+=1
 row={'clip':clip,'frame':frame,'clock_z':z,'orb_state':u,'intersection_groups':dict(counts),'strap_core_intersections':len(overlaps),'minimum_strap_surface_distance_m':distance};records.append(row);print('BOOK CHECK',row,flush=True);return row
for clip,frame in [('weapon_stand_idle',0),('weapon_to_occ_idle',18),('weapon_to_occ_idle',26),('weapon_to_occ_idle',34),('out_of_combat_stand_idle',0)]:evaluate(clip,frame)
# Check the actual cover angle, not only the driver/clock values.
cover_tests=[]
for clip,frame in [('weapon_stand_idle',0),('weapon_to_occ_idle',0),('weapon_to_occ_idle',15),('weapon_to_occ_idle',34),('out_of_combat_stand_idle',0)]:
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply36();a=math.degrees(native_pose('iv_book27_page_l').to_quaternion().rotation_difference(native_pose('iv_book27_page_r').to_quaternion()).angle);a=min(a,360-a);cover_tests.append({'clip':clip,'frame':frame,'cover_separation_degrees':a})
assert max(r['cover_separation_degrees'] for r in cover_tests[:3])<.2
assert min(r['cover_separation_degrees'] for r in cover_tests[3:])>130
(ROOT/'reports/v41_book_opening_review.json').write_text(json.dumps({'passed':True,'samples':cover_tests,'native_game_execution':False},indent=2))
if '--full' in sys.argv:
 for clip in ('weapon_to_occ_idle','out_of_combat_stand_idle'):
  for frame in range(round(actions[clip][0].frame_range[1])+1):evaluate(clip,frame)
report={'passed':all(r['strap_core_intersections']==0 for r in records),'samples':records,'native_full_game_graph_particles_and_physics_executed':False};(ROOT/'reports/v41_book_pose_review.json').write_text(json.dumps(report,indent=2))
if '--checks-only' in sys.argv:raise SystemExit(0)
cam=bpy.data.objects.new('Reading36',bpy.data.cameras.new('Reading36'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for label,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(offset);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=950;scene.render.resolution_y=950;scene.render.resolution_percentage=100
for clip,frame,label in [('weapon_stand_idle',0,'closed'),('weapon_to_occ_idle',26,'opening'),('out_of_combat_stand_idle',0,'open')]:
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply36();checked=geometry()
 for n in ['neck_0','head','hand_R','iv_orb36_state',*reference['mapping'].values(),*names]:
  b=rig.pose.bones[n];b.keyframe_insert('location',frame=frame);b.keyframe_insert('rotation_quaternion',frame=frame);b.keyframe_insert('scale',frame=frame)
 scene.frame_set(frame);assert np.max(np.linalg.norm(geometry()-checked,axis=1))<.001;focus=Vector(geometry().mean(0));cam.location=focus+Vector((2.6,-4.2,3.2));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.05;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v41_book_{label}.png');bpy.ops.render.render(write_still=True)
