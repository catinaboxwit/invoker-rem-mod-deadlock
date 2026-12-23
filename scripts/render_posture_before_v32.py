"""Inspect compiled skeletal book skin with the native pose-space bone algorithm."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rotation
from mathutils import Vector,Quaternion,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));from runtime_common import parse_kv3
prefix=(ROOT/'scripts/review_garments_neck_v21.py').read_text().split('samples=[]')[0].replace('v21_garments_neck.gltf','v30_open_book.gltf').replace('v21_garments_neck_review.gltf','v30_open_book_review.gltf');exec(prefix,globals())
data=json.loads((ROOT/'reports/v30_model.json').read_text());constraints=parse_kv3(data['m_modelInfo']['m_keyValueText'])['BoneConstraintList'];reference=json.loads((ROOT/'config/v23_persona_reference.json').read_text());spec=json.loads((ROOT/'config/v30_skeletal_book.json').read_text());names=list(spec['mapping'].values());book=next(o for o in meshes if any(s.material and s.material.name=='case_straps22' for s in o.material_slots));assert book.data.shape_keys is None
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

cam=bpy.data.objects.new('Posture32',bpy.data.cameras.new('Posture32'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(offset);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=850;scene.render.resolution_y=850;scene.render.resolution_percentage=100
for clip,frame,label,offset in [('weapon_stand_idle',0,'before_side',(4,0,.6))]:
 if clip not in actions:continue
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply();checked=geometry()
 for n in ['neck_0','head','hand_R',*reference['mapping'].values(),*names]:
  b=rig.pose.bones[n];b.keyframe_insert('location',frame=frame);b.keyframe_insert('rotation_quaternion',frame=frame);b.keyframe_insert('scale',frame=frame)
 scene.frame_set(frame);assert np.max(np.linalg.norm(geometry()-checked,axis=1))<.001;focus=Vector((0,0,.8));cam.location=focus+Vector(offset);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.1;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v32_{label}.png');bpy.ops.render.render(write_still=True)
