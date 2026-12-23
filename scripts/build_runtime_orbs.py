"""Bind animated orbs to unused Rem balloon bones without changing the rig.

The graph applies a final balloon_attach -> hand_R FollowBone operation. All
prop deformation is baked in that attachment frame, independent of body motion.
"""
import json
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1]
scene=bpy.context.scene
rig=bpy.data.objects['Rem_Rig']
default=bpy.data.actions['Invoker_Idle_Claw_Orbs']
rig.animation_data_clear()
rig.animation_data_create()
rig.animation_data.action=default
rig.animation_data.action_slot=default.slots[0]
scene.frame_set(0)
bpy.context.view_layer.update()
world=rig.matrix_world.copy()
rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
root_world=world@rest['balloon_attach']
hand_zero=world@rig.pose.bones['hand_R'].matrix
targets=['balloon_scale','balloon_top','balloon_offset_a','balloon_a_0','balloon_a_1','balloon_a_2',
         'balloon_offset_b','balloon_b_0','balloon_b_1','balloon_b_2','balloon_offset_c','balloon_c_0',
         'balloon_c_1','balloon_c_2','balloon_offset_d','balloon_d_0','balloon_d_1','balloon_d_2']
weighted={g.name for mesh in bpy.data.collections['Invoker on Rem'].objects if mesh.type=='MESH' for v in mesh.data.vertices for a in v.groups if a.weight>.001 for g in [mesh.vertex_groups[a.group]]}
assert not (set(targets)|{'balloon_attach'})&weighted
props=bpy.data.collections['Quas Wex Exort - animated candle replacement']
records=[]
for index,orb in enumerate(('Quas','Wex','Exort')):
    arm=bpy.data.objects['Orb_'+orb+'_Rig']
    bones=[b.name for b in arm.data.bones if b.name!='jaw_end']
    assert len(bones)==6
    mapping=dict(zip(bones,targets[index*6:(index+1)*6]))
    meshes=[o for o in props.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==arm for m in o.modifiers)]
    assert len(meshes)==1
    source=meshes[0]
    end=source.vertex_groups.get('jaw_end')
    if end:assert not any(g.group==end.index and g.weight>1e-7 for v in source.data.vertices for g in v.groups)
    mesh=source.copy()
    mesh.data=source.data.copy()
    mesh.name='Runtime_Orb_'+orb
    mesh.parent=None
    zero=source.matrix_world.copy()
    mesh.matrix_world=root_world@hand_zero.inverted()@zero
    bpy.data.collections['Invoker on Rem'].objects.link(mesh)
    for modifier in mesh.modifiers:
        if modifier.type=='ARMATURE':modifier.object=rig
    for group in list(mesh.vertex_groups):
        if group.name in mapping:group.name=mapping[group.name]
        else:mesh.vertex_groups.remove(group)
    records.append({'orb':orb,'armature':arm.name,'source_mesh':source.name,'mesh':mesh.name,
                    'mapping':mapping,'zero':zero,'rest':{b.name:b.matrix_local.copy() for b in arm.data.bones}})
caches=[]
max_scale_error=0
for frame in range(697):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    hand=world@rig.pose.bones['hand_R'].matrix
    desired={}
    for record in records:
        arm=bpy.data.objects[record['armature']]
        source=bpy.data.objects[record['source_mesh']]
        for old,new in record['mapping'].items():
            skin=arm.matrix_world@arm.pose.bones[old].matrix@record['rest'][old].inverted()@arm.matrix_world.inverted()@source.matrix_world
            desired[new]=world.inverted()@root_world@hand.inverted()@skin@record['zero'].inverted()@hand_zero@root_world.inverted()@world@rest[new]
    local={}
    for name,matrix in desired.items():
        bone=rig.data.bones[name]
        local[name]=bone.convert_local_to_pose(matrix,rest[name],parent_matrix=desired.get(bone.parent.name,rest[bone.parent.name]),parent_matrix_local=rest[bone.parent.name],invert=True)
        max_scale_error=max(max_scale_error,max(abs(v-1) for v in local[name].to_scale()))
    caches.append(local)
rig.animation_data_clear()
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
action=bpy.data.actions.new('Invoker_Runtime_Orb_Loop')
action.use_fake_user=True
rig.animation_data_create()
rig.animation_data.action=action
for frame,local in enumerate(caches):
    for name,matrix in local.items():
        p=rig.pose.bones[name]
        p.rotation_mode='QUATERNION'
        p.matrix_basis=matrix
        for attribute in ('location','rotation_quaternion','scale'):p.keyframe_insert(attribute,frame=frame,group=name)
# Verify the actual skinned geometry against the independent source rigs.
errors=[]
for frame in range(0,697,29):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    # Apply exactly the graph's final FollowBone in this validation scene.
    rig.pose.bones['balloon_attach'].matrix=rig.pose.bones['hand_R'].matrix
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    # Source rig anchors follow this same right hand; source body pose is rest
    # here, so the comparison is independent of the authored idle body pose.
    for record in records:
        a=bpy.data.objects[record['mesh']].evaluated_get(graph)
        b=bpy.data.objects[record['source_mesh']].evaluated_get(graph)
        av,bv=a.to_mesh(),b.to_mesh()
        assert len(av.vertices)==len(bv.vertices)
        error=max((a.matrix_world@x.co-b.matrix_world@y.co).length for x,y in zip(av.vertices,bv.vertices))
        errors.append(error)
        a.to_mesh_clear();b.to_mesh_clear()
        assert error<.0002,(record['orb'],frame,error)
for obj in props.objects:
    if obj.type=='MESH':obj.hide_render=True
rig.animation_data.action=default
rig.animation_data.action_slot=default.slots[0]
scene.frame_set(0)
result={'runtime_meshes':[r['mesh'] for r in records],'mapping':{r['orb']:r['mapping'] for r in records},
        'root':'balloon_attach','follow_target':'hand_R','frames':697,'rem_bones':len(rig.data.bones),
        'maximum_deformation_error':max(errors),'maximum_scale_error':max_scale_error,
        'note':'Original authoring rigs retained separately. Runtime reuses only previously unweighted Rem balloon bones.'}
(ROOT/'config/runtime_orbs.json').write_text(json.dumps(result,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime.blend'))
print('RUNTIME ORB RIG VALIDATED',json.dumps(result),flush=True)
