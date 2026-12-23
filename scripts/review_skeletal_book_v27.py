"""Inspect compiled skeletal book skin with the native pose-space bone algorithm."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rotation
from mathutils import Vector,Quaternion,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));from runtime_common import parse_kv3
prefix=(ROOT/'scripts/review_garments_neck_v21.py').read_text().split('samples=[]')[0].replace('v21_garments_neck.gltf','v27_open_book.gltf').replace('v21_garments_neck_review.gltf','v27_open_book_review.gltf');exec(prefix,globals())
data=json.loads((ROOT/'reports/v27_model.json').read_text());constraints=parse_kv3(data['m_modelInfo']['m_keyValueText'])['BoneConstraintList'];reference=json.loads((ROOT/'config/v23_persona_reference.json').read_text());spec=json.loads((ROOT/'config/v27_skeletal_book.json').read_text());names=list(spec['mapping'].values());book=next(o for o in meshes if any(s.material and s.material.name=='case_straps22' for s in o.material_slots));assert book.data.shape_keys is None
wrist=next(c for c in constraints if c['_class']=='COrientConstraint' and c['m_slaves'][0]['m_nBoneHash']==3782808388);fingers=[c for c in constraints if c['_class']=='CParentConstraint' and c['m_targets'][0]['m_nBoneHash']==3782808388];controller=next(c for c in constraints if c['_class']=='CBoneConstraintPoseSpaceBone' and c['m_name']=='persona_book_skeletal_open27');points=np.array([v['m_inputValue'] for v in controller['m_inputList']]);inv=np.linalg.inv(np.linalg.norm(points[:,None]-points[None,:],axis=2));samples=np.array([v['m_outputTransformList'] for v in controller['m_inputList']]);rotvecs=np.array([Rotation.from_quat(row[:,4:8]).as_rotvec() for row in samples])
def quat(v):return Quaternion((v[3],v[0],v[1],v[2]))
def put(name,m):
 rig.pose.bones[name].matrix=rig.matrix_world.inverted()@m@native_rest[name].inverted()@display_rest[name];bpy.context.view_layer.update()
def apply():
 constrain();h=native_pose('hand_R');r=native_pose('arm_lower_R').to_quaternion()@quat(wrist['m_targets'][0]['m_qOffset']);m=r.to_matrix().to_4x4();m.translation=h.translation;put('hand_R',m);h=native_pose('hand_R')
 for name,c in zip(reference['mapping'].values(),fingers):
  t=c['m_targets'][0];m=(h.to_quaternion()@quat(t['m_qOffset'])).to_matrix().to_4x4();m.translation=h@Vector([v*.0254 for v in t['m_vOffset']]);put(name,m)
 parent=native_pose('pillow_1');position=(native_pose('tail_7').inverted()@native_pose('tail_8')).translation/.0254;weights=inv@np.linalg.norm(points-np.array(position),axis=1);total=weights.sum();rv=np.einsum('s,sni->ni',weights,rotvecs)/(total if total>0 else 1);translation=np.einsum('s,sni->ni',weights,samples[:,:,:3]);qs=Rotation.from_rotvec(rv).as_quat()
 for i,name in enumerate(names):
  m=quat(qs[i]).to_matrix().to_4x4();m.translation=Vector(translation[i]*.0254);put(name,parent@m)
 return float(position.z),weights
def geometry():
 ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();used={i for p in m.polygons if book.material_slots[p.material_index].material.name=='invoker_kid_book' for i in p.vertices};p=np.array([list(ev.matrix_world@m.vertices[i].co) for i in sorted(used)]);ev.to_mesh_clear();return p
checks=[]
for name in ('weapon_stand_idle','weapon_to_occ_idle','out_of_combat_stand_idle','weapon_run_n'):
 rig.animation_data.action,rig.animation_data.action_slot=actions[name];rows=[]
 for frame in range(round(rig.animation_data.action.frame_range[1])+1):
  scene.frame_set(frame);z,weights=apply();left=native_pose('iv_book27_page_l').to_quaternion();right=native_pose('iv_book27_page_r').to_quaternion();a=math.degrees(left.rotation_difference(right).angle);a=min(a,360-a);rows.append({'time':frame/30,'guide_z':z,'cover_separation_degrees':a,'basis_sum':float(weights.sum())})
 if name in ('weapon_stand_idle','weapon_run_n'):assert max(r['cover_separation_degrees'] for r in rows)<.2
 elif name=='out_of_combat_stand_idle':assert min(r['cover_separation_degrees'] for r in rows)>130
 else:
  assert max(r['cover_separation_degrees'] for r in rows if r['time']<=.5)<.2
  assert min(r['cover_separation_degrees'] for r in rows if r['time']>=1.1)>130
 checks.append({'clip':name,'samples':rows})
rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle'];scene.frame_set(0);apply();p=geometry();assert np.isfinite(p).all()
parent=native_pose('pillow_1')
for bone_name in names:put(bone_name,parent)
closed=geometry();apply();opened=geometry();movement=float(np.max(np.linalg.norm(opened-closed,axis=1)));assert movement>.25
head=native_pose('head');eye=head@Vector((.081,.085,0));direction=(Vector(opened.mean(0))-eye).normalized();gaze_error=math.degrees((head.to_quaternion()@Vector((0,1,0))).angle(direction));assert gaze_error<15,gaze_error
report={'passed':True,'evaluation':'Compiled page skin and native pose-space bone algorithm; no book shape keys or flex evaluation. Full game graph not executed.','book_render_controls':len(names),'no_book_morph_targets':True,'maximum_real_book_surface_displacement_m':movement,'head_gaze_to_vertex_center_error_degrees':gaze_error,'poses':checks,'live_game_tested':False};(ROOT/'reports/v27_pose_review.json').write_text(json.dumps(report,indent=2));print('SKELETAL BOOK CLOCK/SKIN CHECKS PASSED',flush=True)
cam=bpy.data.objects.new('Book27',bpy.data.cameras.new('Book27'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 l=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(l);l.location=Vector((0,0,.8))+Vector(offset);l.rotation_euler=(Vector((0,0,.8))-l.location).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=800;scene.render.resolution_y=800;scene.render.resolution_percentage=100
for name,frame,label in [('weapon_stand_idle',0,'closed'),('out_of_combat_stand_idle',0,'open'),('weapon_to_occ_idle',24,'opening')]:
 rig.animation_data.action,rig.animation_data.action_slot=actions[name];scene.frame_set(frame);apply();checked=geometry()
 # Rendering re-evaluates the imported FK curves. Bake the reconstructed
 # constraints into this preview action so it cannot reset the page joints.
 for bone_name in ['neck_0','head','hand_R',*reference['mapping'].values(),*names]:
  bone=rig.pose.bones[bone_name];bone.keyframe_insert('location',frame=frame);bone.keyframe_insert('rotation_quaternion',frame=frame);bone.keyframe_insert('scale',frame=frame)
 scene.frame_set(frame);assert np.max(np.linalg.norm(geometry()-checked,axis=1))<.001
 focus=Vector((.08,-.05,.85));cam.location=focus+Vector((2.6,-4.2,2.3));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.2;scene.render.filepath=str(ROOT/'assets/rigged/previews'/('v27_skeletal_book_'+label+'.png'));bpy.ops.render.render(write_still=True)
print('SKELETAL BOOK PREVIEWS SAVED',flush=True)
