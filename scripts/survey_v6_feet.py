import bpy,json
from mathutils import Matrix
r=bpy.data.objects['Rem_Rig'];print('MESHES',[(o.name,len(o.data.vertices)) for o in bpy.data.collections['Invoker on Rem'].objects if o.type=='MESH'],flush=True)
print('FOOT BONES',[b.name for b in r.data.bones if any(s in b.name.lower() for s in ['foot','ankle','toe','ball_'])],flush=True)
r.animation_data_clear();r.animation_data_create();a=bpy.data.actions['Invoker_Idle_Claw_Orbs'];r.animation_data.action=a;r.animation_data.action_slot=a.slots[0];bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
for b in r.pose.bones:
 if any(s in b.name.lower() for s in ['foot','ankle','toe','ball_']):print(b.name,'head',list(r.matrix_world@b.head),'basis',list(b.rotation_quaternion),flush=True)
