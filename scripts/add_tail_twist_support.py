"""Rigid skin each tail ring; interpolate deformation rotations between joints."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1]
rig=bpy.data.objects['Rem_Rig'];mesh=bpy.data.objects['Forged_Dragon_Pillow']
path=ROOT/'config/runtime_dragon_drag.json';c=json.loads(path.read_text());names=c['skin_bones']
metadata=json.loads((ROOT/'reports/dragon_tail_v5_weights.json').read_text());helpers=[];order=[]
rig.animation_data_clear();rig.data.pose_position='REST'
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for j,(left,right) in enumerate(zip(names,names[1:])):
    a=rig.data.edit_bones[left].matrix.copy();b=rig.data.edit_bones[right].matrix.copy();order.append(left)
    q=(b.to_quaternion().inverted()@a.to_quaternion());m=q.to_matrix()
    angles=[math.asin(max(-1,min(1,-m[2][0]))),math.atan2(m[1][0],m[0][0]),math.atan2(m[2][1],m[2][2])]
    for k in range(1,10):
        t=k/10;name=f'iv_tail_round_{j}_{k}';bone=rig.data.edit_bones.new(name)
        matrix=a.copy();matrix.translation=a.translation.lerp(b.translation,t)
        bone.matrix=matrix;bone.length=.025;bone.parent=rig.data.edit_bones[left];bone.use_connect=False
        helpers.append({'name':name,'left':left,'right':right,'t':t,'offset_angles':[math.degrees(v) for v in angles]})
        order.append(name)
order.append(names[-1]);bpy.ops.object.mode_set(mode='OBJECT')
for name in order:
    if name not in mesh.vertex_groups:mesh.vertex_groups.new(name=name)
for ring,ids in enumerate(metadata['rings']):
    for group in mesh.vertex_groups:group.remove(ids)
    mesh.vertex_groups[order[ring]].add(ids,1.,'REPLACE')
c.update(twist_helpers=helpers,skin_deform_order=order,skin_aim_weight=1.,tail_body_bend_guard=True,model_bones=len(rig.data.bones))
path.write_text(json.dumps(c,indent=2));rig.data.pose_position='POSE'
idle=bpy.data.actions['Invoker_Idle_Claw_Orbs'];rig.animation_data_create();rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0]
bpy.context.scene.frame_set(0);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v5.blend'))
print('TWIST SUPPORT',len(helpers),'helpers;',len(order),'skin controls;',len(rig.data.bones),'model bones',flush=True)
