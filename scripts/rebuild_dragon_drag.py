"""Replace pillow skinning with anatomical tail bones and a rigid dragon body."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
ROOT=Path(__file__).resolve().parents[1]
rig=bpy.data.objects['Rem_Rig'];rig.animation_data_clear()
for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
rig.data.pose_position='REST';bpy.context.view_layer.update()
signature={b.name:(b.parent.name if b.parent else None,b.matrix_local.copy()) for b in rig.data.bones}
old=bpy.data.objects['Forged_Dragon_Pillow'];before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/dragon/trainer_dragon.gltf'))
objects=set(bpy.data.objects)-before;source=next(o for o in objects if o.type=='ARMATURE')
mesh=next(o for o in objects if o.type=='MESH' and len(o.data.vertices)>1000)
anchor=source.matrix_world@source.data.bones['tail_4'].head_local
grip=rig.matrix_world@rig.data.bones['pillow_0'].head_local
scale=json.loads((ROOT/'reports/animation_dragon_prototype.json').read_text())['dragon_scale']
rotation=Quaternion((0,0,1),math.pi)@Quaternion((1,0,0),math.pi/2)
fit=Matrix.Translation(grip)@rotation.to_matrix().to_4x4()@Matrix.Scale(scale,4)@Matrix.Translation(-anchor)
original_points=[fit@mesh.matrix_world@v.co for v in mesh.data.vertices]
names=[f'iv_drag_tail{i}' for i in (4,3,2,1,0)]
world_bones={f'iv_drag_tail{i}':fit@source.matrix_world@source.data.bones[f'tail_{i}'].matrix_local for i in range(5)}
for matrix in world_bones.values():
    q=matrix.to_quaternion();p=matrix.translation.copy();matrix.identity();matrix[:]=q.to_matrix().to_4x4();matrix.translation=p
front=fit@source.matrix_world@source.data.bones['head'].head_local
# Legacy rope controls orient their X axis down the chain. Use that convention
# in the new bones while retaining every fitted vertex and its bind position.
for i,name in enumerate(names):
    point=world_bones[name].translation.copy()
    next_point=world_bones[names[i+1]].translation if i<4 else front
    x=(next_point-point).normalized();y=Vector((-1,0,0));y=(y-x*y.dot(x)).normalized()
    matrix=Matrix((x,y,x.cross(y))).transposed().to_4x4();matrix.translation=point
    world_bones[name]=matrix
middle=sum(original_points,Vector())/len(original_points)
probes=[]
for name,point,radius in [('iv_drag_body_front',front,.065),('iv_drag_body_mid',middle,.09)]:
    matrix=world_bones['iv_drag_tail0'].copy();matrix.translation=point
    probes.append({'name':name,'matrix':matrix,'radius':radius*39.37007874})
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for i,name in enumerate(names):
    bone=rig.data.edit_bones.new(name);bone.matrix=rig.matrix_world.inverted()@world_bones[name];bone.length=.02
    bone.parent=rig.data.edit_bones[names[i-1] if i else 'hand_L'];bone.use_connect=False
for probe in probes:
    bone=rig.data.edit_bones.new(probe['name']);bone.matrix=rig.matrix_world.inverted()@probe['matrix'];bone.length=.02
    bone.parent=rig.data.edit_bones['iv_drag_tail0']
bpy.ops.object.mode_set(mode='OBJECT')
source_groups={g.index:g.name for g in mesh.vertex_groups}
weights=[]
for vertex in mesh.data.vertices:
    row={}
    for assignment in vertex.groups:
        name=source_groups[assignment.group]
        target=name.replace('tail_','iv_drag_tail',1) if name.startswith('tail_') else 'iv_drag_tail0'
        row[target]=row.get(target,0)+assignment.weight
    total=sum(row.values());weights.append({n:w/total for n,w in row.items() if w>1e-8})
matrix=fit@mesh.matrix_world
if mesh.data.shape_keys:
    for key in mesh.data.shape_keys.key_blocks:
        for point in key.data:point.co=matrix@point.co
else:
    for vertex in mesh.data.vertices:vertex.co=matrix@vertex.co
for group in list(mesh.vertex_groups):mesh.vertex_groups.remove(group)
groups={name:mesh.vertex_groups.new(name=name) for name in names}
for i,row in enumerate(weights):
    for name,weight in row.items():groups[name].add([i],weight,'REPLACE')
mesh.parent=rig;mesh.matrix_world=Matrix.Identity(4)
for modifier in mesh.modifiers:
    if modifier.type=='ARMATURE':modifier.object=rig
for collection in list(mesh.users_collection):collection.objects.unlink(mesh)
bpy.data.collections['Invoker on Rem'].objects.link(mesh)
bpy.data.objects.remove(old,do_unlink=True);mesh.name='Forged_Dragon_Pillow'
for obj in objects-{mesh}:bpy.data.objects.remove(obj,do_unlink=True)
for name,(parent,matrix) in signature.items():
    bone=rig.data.bones[name];assert (bone.parent.name if bone.parent else None)==parent
    assert max(abs(matrix[i][j]-bone.matrix_local[i][j]) for i in range(4) for j in range(4))<1e-6
native=Matrix.Rotation(math.pi/2,4,'Z')
transforms=[]
for name in names:
    matrix=native@rig.matrix_world@rig.data.bones[name].matrix_local
    transforms.append([v*39.37007874 for v in matrix.translation]+list(matrix.to_quaternion())[1:]+[matrix.to_quaternion().w])
probe_config=[]
for probe in probes:
    matrix=native@rig.matrix_world@rig.data.bones[probe['name']].matrix_local;q=matrix.to_quaternion()
    probe_config.append({'name':probe['name'],'native_transform':[v*39.37007874 for v in matrix.translation]+list(q)[1:]+[q.w],
                         'radius_source_units':probe['radius']})
tailpoints=[world_bones[n].translation for n in names]
minimum=min(p.z for p in original_points)
body_radius=max(.02,tailpoints[-1].z-minimum)
report={'source':'models/heroes/invoker_kid/invoker_kid_trainer_dragon.vmdl_c','physics_reference':'Tidehunter left-hand fish',
    'bones':names,'native_transforms':transforms,'model_bones':len(rig.data.bones),'original_bones_unchanged':len(signature),
    'body_uniform_scale':scale,'tail_resized':False,'body_shape':'Original vertices, rigid body; original tail blending retained.',
    'tail_segment_lengths_m':[(b-a).length for a,b in zip(tailpoints,tailpoints[1:])],
    'body_extent_below_tail_base_m':body_radius,'mesh_vertices':len(weights),
    'max_weight_error':max(abs(sum(row.values())-1) for row in weights),
    'body_probes':probe_config,'pillow_weights_removed':True,'grip_parent':'hand_L','game_tested':False}
(ROOT/'config/runtime_dragon_drag.json').write_text(json.dumps(report,indent=2))
rig.data.pose_position='POSE';idle=bpy.data.actions['Invoker_Idle_Claw_Orbs']
rig.animation_data_create();rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0];bpy.context.scene.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v3.blend'))
print('ANATOMICAL DRAGON DRAG SAVED',json.dumps(report),flush=True)
