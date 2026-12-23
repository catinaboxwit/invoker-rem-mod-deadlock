"""Pillow-centered dragon fit, thicker grip tail and native-motion morph bank."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
scene=bpy.context.scene;rig=bpy.data.objects['Rem_Rig'];dragon=bpy.data.objects['Forged_Dragon_Pillow']
rig.animation_data_clear()
for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
rig.data.pose_position='REST';bpy.context.view_layer.update()
config=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
reference=json.loads((ROOT/'reports/dragon_v4_fit_reference.json').read_text())
original={b.name:(b.parent.name if b.parent else None,b.matrix_local.copy()) for b in rig.data.bones if not b.name.startswith('iv_drag_')}
old_points=[dragon.matrix_world@v.co for v in dragon.data.vertices]
old_matrices={n:rig.matrix_world@rig.data.bones[n].matrix_local for n in config['bones']}
center=Vector(reference['dragon_body']['center']);destination=Vector(reference['pillow']['center'])
body_scale=1.6;tail_width=1.75;tail_length=1.2
body_fit=Matrix.Translation(destination)@Matrix.Scale(body_scale,4)@Matrix.Translation(-center)
grip=old_matrices[config['bones'][0]].translation.copy();base=body_fit@old_matrices[config['bones'][-1]].translation
lengths=[(old_matrices[b].translation-old_matrices[a].translation).length for a,b in zip(config['bones'],config['bones'][1:])]
total=sum(lengths)*tail_length
fractions=[0.]+[sum(lengths[:i])/sum(lengths) for i in range(1,5)]
def curve(t,height):
    a=grip.lerp(base,1/3)+Vector((0,0,height));b=grip.lerp(base,2/3)+Vector((0,0,height))
    return grip*(1-t)**3+a*(3*t*(1-t)**2)+b*(3*t*t*(1-t))+base*t**3
low,high=0.,.5
for _ in range(50):
    height=(low+high)/2;points=[curve(t,height) for t in fractions]
    if sum((b-a).length for a,b in zip(points,points[1:]))<total:low=height
    else:high=height
tail_points=[curve(t,(low+high)/2) for t in fractions]
new_matrices={}
# Probe translations are native Z-up with a 90-degree world-forward rotation.
inverse_native=Matrix.Rotation(-math.pi/2,4,'Z')
front=body_fit@(rig.matrix_world@rig.data.bones['iv_drag_body_front'].head_local)
for i,name in enumerate(config['bones']):
    x=((tail_points[i+1] if i<4 else front)-tail_points[i]).normalized()
    y=Vector((-1,0,0));y=(y-x*y.dot(x)).normalized()
    matrix=Matrix((x,y,x.cross(y))).transposed().to_4x4();matrix.translation=tail_points[i];new_matrices[name]=matrix
groups={g.index:g.name for g in dragon.vertex_groups}
for vertex,point in zip(dragon.data.vertices,old_points):
    if all(groups[g.group]=='iv_drag_tail0' for g in vertex.groups if g.weight>1e-8):
        vertex.co=dragon.matrix_world.inverted()@(body_fit@point)
    else:
        result=Vector()
        for assignment in vertex.groups:
            if assignment.weight<=1e-8:continue
            name=groups[assignment.group]
            if name=='iv_drag_tail0':position=body_fit@point
            else:
                local=old_matrices[name].inverted()@point
                local.x*=1.25 if name=='iv_drag_tail4' and local.x<0 else tail_length
                local.y*=tail_width;local.z*=tail_width
                position=new_matrices[name]@local
            result+=position*assignment.weight
        vertex.co=dragon.matrix_world.inverted()@result
probe_positions={p['name']:body_fit@(rig.matrix_world@rig.data.bones[p['name']].head_local) for p in config['body_probes']}
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for name,matrix in new_matrices.items():rig.data.edit_bones[name].matrix=rig.matrix_world.inverted()@matrix
for name,point in probe_positions.items():
    matrix=new_matrices['iv_drag_tail0'].copy();matrix.translation=point;rig.data.edit_bones[name].matrix=rig.matrix_world.inverted()@matrix
bpy.ops.object.mode_set(mode='OBJECT')
for name,(parent,matrix) in original.items():
    bone=rig.data.bones[name];assert (bone.parent.name if bone.parent else None)==parent
    assert max(abs(matrix[i][j]-bone.matrix_local[i][j]) for i in range(4) for j in range(4))<1e-6

# Use original animated geometry, but remove its pelvis/world motion and keep
# the entire gripped tail fixed. Small deformations make a restrained live prop.
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/dragon/animation_reference/dragon.gltf'))
objects=set(bpy.data.objects)-before;source=next(o for o in objects if o.type=='ARMATURE')
source_mesh=max((o for o in objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
assert len(source_mesh.data.vertices)==len(dragon.data.vertices)
actions={s.action.name:(s.action,s.action_slot) for t in source.animation_data.nla_tracks for s in t.strips}
source.animation_data_clear();source.animation_data_create()
root_rest=source.matrix_world@source.data.bones['pelvis'].matrix_local
anchor=source.matrix_world@source.data.bones['tail_4'].head_local
from mathutils import Quaternion
rotation=Quaternion((0,0,1),math.pi)@Quaternion((1,0,0),math.pi/2)
source_fit=Matrix.Translation(grip)@rotation.to_matrix().to_4x4()@Matrix.Scale(config['body_uniform_scale'],4)@Matrix.Translation(-anchor)
source_rest=[source_mesh.matrix_world@v.co for v in source_mesh.data.vertices]
source_names={g.index:g.name for g in source_mesh.vertex_groups}
non_tail=[sum(a.weight for a in v.groups if not source_names[a.group].startswith('tail_')) for v in source_mesh.data.vertices]
for vertex in dragon.data.vertices:
    if any(groups[g.group]!='iv_drag_tail0' and g.weight>1e-8 for g in vertex.groups):non_tail[vertex.index]=0.
if not dragon.data.shape_keys:dragon.shape_key_add(name='Basis')
basis=[v.co.copy() for v in dragon.data.vertices]
bank=[];cycles={}
for state,source_name,intensity in [('idle','forge_spirit_idle',.25),('move','forge_spirit_run',.15)]:
    action,slot=actions[source_name];source.animation_data.action=action;source.animation_data.action_slot=slot
    first,last=action.frame_range;cycles[state]=max(1,round(last-first))
    for phase in range(8):
        scene.frame_set(round(first+(last-first)*phase/8));bpy.context.view_layer.update()
        normalized=root_rest@(source.matrix_world@source.pose.bones['pelvis'].matrix).inverted()
        evaluated=source_mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());data=evaluated.to_mesh()
        name=f'dragon_{state}_{phase:02}';key=dragon.shape_key_add(name=name)
        for i,vertex in enumerate(data.vertices):
            delta=body_fit@source_fit@normalized@(evaluated.matrix_world@vertex.co)-body_fit@source_fit@source_rest[i]
            key.data[i].co=basis[i]+dragon.matrix_world.inverted().to_3x3()@(delta*(intensity*non_tail[i]))
        evaluated.to_mesh_clear();bank.append({'name':name,'state':state,'phase':phase,'source':source_name,'intensity':intensity})
for obj in objects:bpy.data.objects.remove(obj,do_unlink=True)

guides=['hat_flop_0','hat_flop_1','ear_1_L','ear_2_L','ear_1_R','ear_2_R','tail_finger_4','pillow_w_tassel_0','pillow_s_tassel_0','pillow_e_tassel_0','tail_finger_5','pillow_n_tassel_1','tail_finger_0','tail_finger_1','tail_finger_2','tail_finger_3']
weighted={obj.vertex_groups[a.group].name for obj in bpy.data.collections['Invoker on Rem'].objects if obj.type=='MESH' for vertex in obj.data.vertices for a in vertex.groups if a.weight>1e-7}
assert not set(guides)&weighted
rig.data.pose_position='POSE'
for item,guide in zip(bank,guides):item['guide_bone']=guide;item['target_bone']=rig.data.bones[guide].parent.name
for state in ('idle','move'):
    rig.animation_data_clear()
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    action=bpy.data.actions.new('Dragon_Alive_'+state.title());action.use_fake_user=True
    rig.animation_data_create();rig.animation_data.action=action
    duration=696;period=duration/max(1,round(duration/cycles[state]))
    for frame in range(duration+1):
        phase=(frame/period)%1*8
        for item in bank:
            weight=max(0,1-min(abs(phase-item['phase']),8-abs(phase-item['phase']))) if item['state']==state else 0
            bone=rig.data.bones[item['guide_bone']];parent=bone.parent
            local=parent.matrix_local.inverted()@bone.matrix_local;direction=-local.translation.normalized()
            y=direction.cross(Vector((1,0,0)))
            if y.length<.1:y=direction.cross(Vector((0,1,0)))
            y.normalize();angle=math.radians(90*(1-weight))
            z=direction*math.cos(angle)+y.cross(direction)*math.sin(angle);x=y.cross(z)
            desired=Matrix((x,y,z)).transposed().to_quaternion()
            pose=rig.pose.bones[bone.name];pose.rotation_mode='QUATERNION';pose.rotation_quaternion=local.to_quaternion().inverted()@desired
            pose.location=(0,0,0);pose.scale=(1,1,1)
            pose.keyframe_insert('rotation_quaternion',frame=frame,group=bone.name)
            pose.keyframe_insert('location',frame=frame,group=bone.name)
            pose.keyframe_insert('scale',frame=frame,group=bone.name)
    print('BAKED DRAGON GUIDES',state,flush=True)
rig.animation_data_clear()
for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
native=Matrix.Rotation(math.pi/2,4,'Z')
def transform(name):
    matrix=native@rig.matrix_world@rig.data.bones[name].matrix_local;q=matrix.to_quaternion()
    return [v*39.37007874 for v in matrix.translation]+list(q)[1:]+[q.w]
config.update(native_transforms=[transform(n) for n in config['bones']],model_bones=len(rig.data.bones),body_scale_increase=body_scale,
              body_center=list(destination),pillow_reference=reference['pillow'],tail_resized=True,tail_width_factor=tail_width,
              tail_length_factor=tail_length,tail_segment_lengths_m=[(b-a).length for a,b in zip(tail_points,tail_points[1:])],
              body_shape='Enlarged at pillow center; restrained native idle/run morphs; root motion removed.')
for probe,radius in zip(config['body_probes'],(.065,.09)):
    probe['native_transform']=transform(probe['name']);probe['radius_source_units']=radius*body_scale*39.37007874
config['tail_base_radius_source_units']=.05*body_scale*39.37007874
(ROOT/'config/runtime_dragon_drag.json').write_text(json.dumps(config,indent=2))
life={'bank':bank,'guides':guides,'cycles':cycles,'driver':'Native CBoneConstraintDotToMorph; guides masked to unweighted bones.',
      'body_root_motion_removed':True,'tail_morphs_locked':True,'game_tested':False}
(ROOT/'config/runtime_dragon_life.json').write_text(json.dumps(life,indent=2))
# Capture a conservative collision envelope over all source animation poses.
body_ids=[i for i,v in enumerate(dragon.data.vertices) if all(groups[g.group]=='iv_drag_tail0' for g in v.groups if g.weight>1e-8)]
swept=[dragon.matrix_world@basis[i] for i in body_ids]
for key in list(dragon.data.shape_keys.key_blocks)[1:]:swept.extend(dragon.matrix_world@key.data[i].co for i in body_ids)
config['body_swept_bounds']={'min':[min(p[a] for p in swept) for a in range(3)],'max':[max(p[a] for p in swept) for a in range(3)]}
centers=[tail_points[-1]]+list(probe_positions.values());radii=[0.,0.,0.]
for point in swept:
    index=min(range(3),key=lambda i:(point-centers[i]).length_squared);radii[index]=max(radii[index],(point-centers[index]).length)
config['body_guard_spheres']=[{'name':name,'radius_m':radius+.012} for name,radius in zip(['iv_drag_tail0']+list(probe_positions),radii)]
import numpy as np
cloud=np.array([list(p) for p in swept],dtype=float)
centers_array=[cloud.mean(axis=0)]
for _ in range(19):
    distances=np.min(np.sum((cloud[:,None,:]-np.array(centers_array)[None,:,:])**2,axis=2),axis=1)
    centers_array.append(cloud[int(np.argmax(distances))])
centers_array=np.array(centers_array)
for _ in range(10):
    assignment=np.argmin(np.sum((cloud[:,None,:]-centers_array[None,:,:])**2,axis=2),axis=1)
    for i in range(len(centers_array)):
        if np.any(assignment==i):centers_array[i]=cloud[assignment==i].mean(axis=0)
guards=[]
for i,point in enumerate(centers_array):
    selected=cloud[assignment==i]
    radius=float(np.max(np.linalg.norm(selected-point,axis=1)))+.008
    native_point=native@Vector(point)
    guards.append({'name':f'iv_guard_body_{i:02}','native_transform':[v*39.37007874 for v in native_point]+transform('iv_drag_tail0')[3:],
                   'radius_m':radius,'rest_center':point.tolist()})
config['body_guards']=guards
config['tail_collision_radii_m']=[.018,.024,.028,.032,.015]
config['self_collision_padding_m']=.008
(ROOT/'config/runtime_dragon_drag.json').write_text(json.dumps(config,indent=2))
for key in dragon.data.shape_keys.key_blocks:key.value=0
idle=bpy.data.actions['Invoker_Idle_Claw_Orbs'];rig.animation_data_create();rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0]
scene.frame_set(0);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v4.blend'))
print('LARGER LIVE DRAGON READY',json.dumps({'center':list(destination),'scale':body_scale,'tail_total':total,'morphs':len(bank)}),flush=True)
