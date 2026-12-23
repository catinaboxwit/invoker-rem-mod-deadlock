"""Garment-only cloth chains and a Tornado second-jump action."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
scene=bpy.context.scene
rig=bpy.data.objects['Rem_Rig']
rig.animation_data_clear()
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
rig.data.pose_position='REST'
bpy.context.view_layer.update()
original={b.name:(b.parent.name if b.parent else None,b.matrix_local.copy()) for b in rig.data.bones}
world=rig.matrix_world.copy();rest={n:m for n,(_,m) in original.items()}
chains=[]
def add_chain(name,parent,points):
    names=[]
    for i,point in enumerate(points):
        bone=rig.data.edit_bones.new(f'iv_cloth_{name}_{i}')
        bone.head=world.inverted()@Vector(point);bone.tail=bone.head+Vector((0,0,.015))
        bone.parent=rig.data.edit_bones[names[-1] if names else parent]
        names.append(bone.name)
    chains.append({'name':name,'parent':parent,'bones':names,'points':[list(p) for p in points]})
meshes={name:bpy.data.objects[name] for name in ('Invoker_Sleeves','Invoker_Cape')}
positions={}
for name,obj in meshes.items():
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
    assert len(mesh.vertices)==len(obj.data.vertices)
    positions[name]=[evaluated.matrix_world@v.co for v in mesh.vertices]
    evaluated.to_mesh_clear()
bpy.ops.object.select_all(action='DESELECT');rig.hide_set(False);rig.select_set(True)
bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for side,sign in [('L',1),('R',-1)]:
    for column in range(4):
        angle=math.tau*column/4
        add_chain(f'sleeve_{side}_{column}','arm_lower_'+side,[Vector((sign*(.38+.075*math.cos(angle)),.035+.075*math.sin(angle),z)) for z in (.69,.575,.46,.345)])
cape=positions['Invoker_Cape']
for column in range(5):
    x=-.48+.24*column;nearby=sorted(cape,key=lambda p:abs(p.x-x))[:max(30,len(cape)//6)]
    points=[]
    for z in (.77,.63,.49,.35):
        local=sorted(nearby,key=lambda p:abs(p.z-z))[:12]
        points.append(Vector((sum(p.x for p in local)/len(local),sum(p.y for p in local)/len(local),z)))
    add_chain(f'cape_{column}','spine_2',points)
bpy.ops.object.mode_set(mode='OBJECT')
assert len(rig.data.bones)==335
for name,(parent,matrix) in original.items():
    bone=rig.data.bones[name]
    assert (bone.parent.name if bone.parent else None)==parent
    assert max(abs(matrix[i][j]-bone.matrix_local[i][j]) for i in range(4) for j in range(4))<1e-6
weight_report={}
for name,obj in meshes.items():
    groups={b:obj.vertex_groups.new(name=b) for c in chains for b in c['bones']};count=0
    for vertex,point in zip(obj.data.vertices,positions[name]):
        kind='sleeve_'+('L' if point.x>0 else 'R') if name=='Invoker_Sleeves' else 'cape'
        candidates=[c for c in chains if c['name'].startswith(kind)]
        top=.69 if kind.startswith('sleeve') else .77
        amount=max(0,min(.85,(top-point.z)/(.32 if kind.startswith('sleeve') else .40)))
        if amount<=.001:continue
        chain=min(candidates,key=lambda c:min((Vector(p)-point).length_squared for p in c['points']))
        t=max(0,min(3,(top-point.z)/((top-(.345 if kind.startswith('sleeve') else .35))/3)))
        low=min(2,int(t));fraction=t-low
        for index,weight in [(g.group,g.weight) for g in vertex.groups]:obj.vertex_groups[index].add([vertex.index],weight*(1-amount),'REPLACE')
        groups[chain['bones'][low]].add([vertex.index],amount*(1-fraction),'REPLACE')
        groups[chain['bones'][low+1]].add([vertex.index],amount*fraction,'REPLACE')
        weights=sorted([(g.group,g.weight) for g in vertex.groups if g.weight>1e-7],key=lambda pair:-pair[1])
        for index,_ in weights[4:]:obj.vertex_groups[index].remove([vertex.index])
        total=sum(weight for _,weight in weights[:4])
        for index,weight in weights[:4]:obj.vertex_groups[index].add([vertex.index],weight/total,'REPLACE')
        count+=1
    weight_report[name]=count
rig.data.pose_position='POSE'
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/ability_reference/persona.gltf'))
objects=set(bpy.data.objects)-before;source=next(o for o in objects if o.type=='ARMATURE')
binding=next((s.action,s.action_slot) for t in source.animation_data.nla_tracks for s in t.strips if s.action.name=='invoker_tornado')
source.animation_data_clear();source.animation_data_create();source.animation_data.action,source.animation_data.action_slot=binding
source_rest={b.name:(source.matrix_world@b.matrix_local).copy() for b in source.data.bones};common=set(source_rest)&set(rest)
idle=bpy.data.actions['Invoker_Idle_Claw_Orbs']
rig.animation_data_create();rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0]
scene.frame_set(0);bpy.context.view_layer.update()
carry_names={n for n in rest if n in ('clavicle_L','arm_upper_L','arm_lower_L','hand_L','attachHand_L') or (n.startswith('finger_') and n.endswith('_L')) or n.startswith('pillow_')}
carry={n:rig.pose.bones[n].matrix_basis.copy() for n in carry_names}
rig.animation_data_clear()
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
action=bpy.data.actions.new('Invoker_DoubleJump_Tornado');action.use_fake_user=True
rig.animation_data_create();rig.animation_data.action=action
cap=json.loads((ROOT/'reports/idle_orbs_neck.json').read_text())['neck_vertical_cap']
first,last=map(round,binding[0].frame_range)
for frame in range(first,last+1):
    scene.frame_set(frame);bpy.context.view_layer.update();pose={}
    for bone in rig.data.bones:
        name=bone.name
        if name not in rest:continue
        parent=bone.parent
        inherited=pose[parent.name]@rest[parent.name].inverted()@rest[name] if parent else rest[name].copy()
        if name in carry:desired=bone.convert_local_to_pose(carry[name],rest[name],parent_matrix=pose[parent.name],parent_matrix_local=rest[parent.name])
        elif name in common:
            delta=(source.matrix_world@source.pose.bones[name].matrix).to_quaternion()@source_rest[name].to_quaternion().inverted()
            rotation=world.to_quaternion().inverted()@delta@(world@rest[name]).to_quaternion()
            desired=rotation.to_matrix().to_4x4();desired.translation=inherited.translation
        else:desired=inherited
        if name=='head':
            head=world@desired.translation;neck=world@pose['neck_0'].translation
            head.z-=max(0,head.z-neck.z-cap);desired.translation=world.inverted()@head
        pose[name]=desired;p=rig.pose.bones[name];p.rotation_mode='QUATERNION'
        p.matrix_basis=bone.convert_local_to_pose(desired,rest[name],parent_matrix=pose[parent.name] if parent else Matrix.Identity(4),parent_matrix_local=rest[parent.name] if parent else Matrix.Identity(4),invert=True)
        p.keyframe_insert('rotation_quaternion',frame=frame,group=name);p.keyframe_insert('location',frame=frame,group=name)
for obj in objects:bpy.data.objects.remove(obj,do_unlink=True)
rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0];scene.frame_set(0)
report={'original_model_bones':len(original),'model_bones':len(rig.data.bones),'added_cloth_bones':52,'chains':chains,'weighted_vertices':weight_report,
        'double_jump':{'action':action.name,'source':'invoker_tornado','frames':last-first+1,'root_translation':'Game controls trajectory; no authored jump displacement.'},'game_tested':False}
colliders=[]
for parent,end,radius in [('spine_0','spine_2',.115)]+[(f'arm_upper_{s}',f'arm_lower_{s}',.037) for s in ('L','R')]+[(f'arm_lower_{s}',f'hand_{s}',.033) for s in ('L','R')]+[(f'leg_upper_{s}',f'leg_lower_{s}',.065) for s in ('L','R')]:
    endpoint=rest[parent].inverted()@rest[end].translation
    colliders.append({'name':'invoker_collision_'+parent,'parent':parent,'a':[0.,0.,0.],
                      'b':[v*39.37007874 for v in endpoint],'radius':radius*39.37007874})
report['colliders']=colliders
(ROOT/'config/runtime_garments.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v2.blend'))
print('RUNTIME UPGRADE SAVED',json.dumps(weight_report),flush=True)
