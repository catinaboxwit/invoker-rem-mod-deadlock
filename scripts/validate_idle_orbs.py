"""Check the saved idle/orb prototype's weights, footprint, neck cap and loop."""
import json
from pathlib import Path
import bpy
from mathutils import Matrix

root=Path(__file__).resolve().parents[1]
report=json.loads((root/'reports/idle_orbs_neck.json').read_text())
rig=bpy.data.objects['Rem_Rig']
original=json.loads((root/'reports/rem.json').read_text())['armatures'][0]
assert {b.name:b.parent.name if b.parent else None for b in rig.data.bones}=={b['name']:b['parent'] for b in original['bones']}
props=bpy.data.collections['Quas Wex Exort - animated candle replacement']
arms=[o for o in props.objects if o.type=='ARMATURE']
assert len(arms)==3 and all(len(a.data.bones)==7 for a in arms)
anchor=bpy.data.objects['Orb_Claw_Anchor']
assert anchor.parent==rig and anchor.parent_bone=='hand_R'
for mesh in [o for o in props.objects if o.type=='MESH']:
    arm=next(m.object for m in mesh.modifiers if m.type=='ARMATURE')
    assert arm in arms
    assert all(g.name in arm.data.bones for g in mesh.vertex_groups)
    for v in mesh.data.vertices:
        assert abs(sum(a.weight for a in v.groups)-1)<1e-5
neck=[]
for name in [a['action'] for a in report['updated_body_actions']]+['Invoker_Idle_Claw_Orbs']:
    rig.animation_data_clear()
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    action=bpy.data.actions[name]
    rig.animation_data_create()
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    for frame in sorted(set([round(action.frame_range[0]),round(sum(action.frame_range)/2),round(action.frame_range[1])])):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        value=(rig.matrix_world@rig.pose.bones['head'].head).z-(rig.matrix_world@rig.pose.bones['neck_0'].head).z
        assert value<=report['neck_vertical_cap']+1e-4,(name,frame,value)
        neck.append({'action':name,'frame':frame,'vertical_length':value})
action=bpy.data.actions['Invoker_Idle_Claw_Orbs']
rig.animation_data.action=action
rig.animation_data.action_slot=action.slots[0]
endpoints=[]
for frame in (0,report['idle_display_frames']):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    points=[]
    for mesh in [o for o in props.objects if o.type=='MESH']:
        obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        data=obj.to_mesh()
        points.extend(obj.matrix_world@v.co for v in data.vertices)
        obj.to_mesh_clear()
    endpoints.append(points)
loop_error=max((a-b).length for a,b in zip(*endpoints))
assert loop_error<1e-4,loop_error
result={'rem_hierarchy_matches':True,'orb_rigs':3,'orb_bones_each':7,'neck_samples':neck,'orb_loop_closure_error':loop_error}
(root/'reports/idle_orbs_validation.json').write_text(json.dumps(result,indent=2))
print('VALIDATED',len(neck),'neck samples and three orb rigs; loop error',loop_error)
