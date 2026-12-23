"""Bake the actual four IK goals consumed by Rem's gameplay graph."""
import bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];rig=bpy.data.objects['Rem_Rig'];scene=bpy.context.scene
hidden={o.name:o.hide_viewport for o in scene.objects if o.type=='MESH'}
for n in hidden:bpy.data.objects[n].hide_viewport=True
rig.data.pose_position='POSE';pairs={'leg_L_IKTARGET':'ankle_L','leg_R_IKTARGET':'ankle_R','weaponHand_L':'hand_L','weaponHand_R':'hand_R'}
names=['Invoker_Idle_Claw_Orbs']+[f'Invoker_Run_{i:02}' for i in range(1,7)]+[f'Invoker_Ranged_{i:02}' for i in range(1,8)]+['Rem_Cast_Stand','Rem_Cast_SackToss','Invoker_DoubleJump_Tornado']
reports=[]
for name in names:
    action=bpy.data.actions[name];rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    first,last=map(round,action.frame_range);cache=[];before={n:0. for n in pairs};after={n:0. for n in pairs}
    for frame in range(first,last+1):
        scene.frame_set(frame);bpy.context.view_layer.update()
        values={n:rig.pose.bones[end].matrix.copy() for n,end in pairs.items()};cache.append(values)
        for n,m in values.items():before[n]=max(before[n],(rig.pose.bones[n].matrix.translation-m.translation).length)
    for frame,values in zip(range(first,last+1),cache):
        scene.frame_set(frame)
        for n,m in values.items():
            p=rig.pose.bones[n];p.rotation_mode='QUATERNION';p.matrix=m
            for attr in ('location','rotation_quaternion','scale'):p.keyframe_insert(attr,frame=frame,group=n)
    for frame in range(first,last+1):
        scene.frame_set(frame);bpy.context.view_layer.update()
        for n,end in pairs.items():after[n]=max(after[n],(rig.pose.bones[n].matrix.translation-rig.pose.bones[end].matrix.translation).length)
    # Rem's sack toss carries animated nonuniform scale; decomposing it to
    # loc/quat/scale leaves sub-millimetre shear error. Custom actions are rigid.
    tolerance=.001 if name.startswith('Rem_') else 1e-5
    assert max(after.values())<tolerance,(name,after)
    reports.append({'action':name,'maximum_target_effector_error_before_m':before,'maximum_target_effector_error_after_m':after})
    print('BAKED',name,'before',max(before.values()),'after',max(after.values()),flush=True)
(ROOT/'reports/v9_ik_goal_bake.json').write_text(json.dumps({'passed':True,'graph_goals':pairs,'actions':reports,'game_tested':False},indent=2))
rig.animation_data.action=bpy.data.actions['Invoker_Idle_Claw_Orbs'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0)
for n,value in hidden.items():bpy.data.objects[n].hide_viewport=value
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v9.blend'))
