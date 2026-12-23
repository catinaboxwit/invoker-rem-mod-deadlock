"""Compiled skin response and point-constraint math review; no native cloth solver."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1];scene=bpy.context.scene;scene.render.fps=30
for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
path=ROOT/'assets/compiled_review/v21_garments_neck.gltf';g=json.loads(path.read_text())
for a in g.get('animations',[]):a['name']=a['name'].replace('\\','/').split('/')[-1]
short=path.with_name('v21_garments_neck_review.gltf');short.write_text(json.dumps(g));bpy.ops.import_scene.gltf(filepath=str(short))
rig=next(o for o in scene.objects if o.type=='ARMATURE');meshes=[o for o in scene.objects if o.type=='MESH' and not o.name.startswith('Icosphere')]
actions={s.action.name:(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips}
rig.animation_data_clear();rig.animation_data_create()
# Blender changes display bone axes during import. Recover native joint frames
# from original glTF nodes instead of treating the display axes as runtime axes.
parents={child:i for i,n in enumerate(g['nodes']) for child in n.get('children',[])};world={}
def local(node):
 if 'matrix' in node:return Matrix([node['matrix'][i:i+4] for i in range(0,16,4)]).transposed()
 q=node.get('rotation',[0,0,0,1]);return Matrix.LocRotScale(Vector(node.get('translation',[0,0,0])),Quaternion((q[3],q[0],q[1],q[2])),Vector(node.get('scale',[1,1,1])))
def bind(i):
 if i not in world:world[i]=(bind(parents[i]) if i in parents else Matrix.Identity(4))@local(g['nodes'][i])
 return world[i]
axis=Matrix.Rotation(math.pi/2,4,'X');native_rest={n['name']:axis@bind(i) for i,n in enumerate(g['nodes']) if n.get('name') in rig.data.bones}
display_rest={b.name:rig.matrix_world@b.matrix_local for b in rig.data.bones}
dyn=json.loads((ROOT/'config/v21_garment_dynamics.json').read_text())
def native_pose(name):return rig.matrix_world@rig.pose.bones[name].matrix@display_rest[name].inverted()@native_rest[name]
def constrain():
 for n in dyn['neck_constraints']:
  slave,target=n['children'];bone=rig.pose.bones[slave['parent_bone']];pose=rig.matrix_world@bone.matrix
  goal=native_pose(target['parent_bone'])@Vector([v/39.37007874015748 for v in target['relative_origin']])
  pose.translation=pose.translation.lerp(goal,slave['weight']);bone.matrix=rig.matrix_world.inverted()@pose;bpy.context.view_layer.update()
def length():return (rig.pose.bones['head'].head-rig.pose.bones['neck_0'].head).length
samples=[]
for name,(action,slot) in actions.items():
 if name not in ('weapon_stand_idle','shoot_idle'):continue
 rig.animation_data.action=action;rig.animation_data.action_slot=slot
 start,end=map(round,action.frame_range)
 for frame in range(start,end+1,max(1,(end-start)//15)):
  scene.frame_set(frame);bpy.context.view_layer.update();old=length();rot=rig.pose.bones['head'].matrix.to_quaternion();constrain();new=length();after=rig.pose.bones['head'].matrix.to_quaternion()
  error=rot.rotation_difference(after).angle
  assert new>0.04 and new<old,(name,frame,old,new)
  assert error<.001,(name,frame,error)
  samples.append({'clip':name,'frame':frame,'old_head_neck_distance_m':old,'new_head_neck_distance_m':new,'head_rotation_error_radians':error})
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);bpy.context.view_layer.update();constrain()
def points():
 graph=bpy.context.evaluated_depsgraph_get();result=[]
 for obj in meshes:
  evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();result.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
 return result
baseline=points();responses=[]
names=sorted({r['joint_name'] for c in dyn['chains'] for r in c['joints'] if r['simulate']})
for name in names:
 bone=rig.pose.bones[name];saved=bone.matrix_basis.copy();bone.rotation_mode='QUATERNION';bone.rotation_quaternion=bone.rotation_quaternion@Quaternion((0,0,1),math.radians(6));bpy.context.view_layer.update()
 distances=[(a-b).length for a,b in zip(points(),baseline)];response={'bone':name,'maximum_vertex_motion_m':max(distances),'moved_vertices':sum(d>1e-6 for d in distances)}
 assert response['moved_vertices']>0,name
 responses.append(response);bone.matrix_basis=saved;bpy.context.view_layer.update()
report={'passed':True,'evaluation':'Original compiled glTF skin with compiled point-constraint settings; illustrative 6-degree bone perturbations; no native cloth integration.',
 'neck_pose_samples':samples,'neck_mean_before_m':sum(s['old_head_neck_distance_m'] for s in samples)/len(samples),'neck_mean_after_m':sum(s['new_head_neck_distance_m'] for s in samples)/len(samples),
 'neck_rotation_preserved':True,'new_cloth_bones_deform_the_render_mesh':responses,'native_cloth_executed':False,'live_game_tested':False}
(ROOT/'reports/v21_pose_skin_response.json').write_text(json.dumps(report,indent=2));print('NECK/SKIN RESPONSE PASSED',len(samples),'poses;',len(responses),'cloth controls',flush=True)
camera=bpy.data.objects.new('ReviewCamera',bpy.data.cameras.new('ReviewCamera'));scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO'
scene.world.color=(.2,.2,.2);target=Vector((0,0,.8))
for name,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),300),('rim',(0,3,3),500)]:
 l=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(l);l.location=target+Vector(offset);l.rotation_euler=(target-l.location).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.render.resolution_x=1000;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
def render(filename,focus,offset,scale):
 camera.location=focus+Vector(offset);camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale;scene.render.filepath=str(ROOT/'assets/rigged/previews'/filename);bpy.ops.render.render(write_still=True)
scene.frame_set(0);bpy.context.view_layer.update();focus=rig.matrix_world@rig.pose.bones['head'].head-Vector((0,0,.08))
render('v21_neck_before.png',focus,(2,-4,1.2),.85)
constrain();render('v21_neck_after.png',focus,(2,-4,1.2),.85)
render('v21_garments_front.png',Vector((0,0,.72)),(2.6,-4.2,2.3),1.9)
render('v21_garments_back.png',Vector((0,0,.85)),(-2.6,4.2,1.8),1.7)
print('COMPILED GARMENT/NECK REVIEW COMPLETE; cloth is not simulated.',flush=True)
