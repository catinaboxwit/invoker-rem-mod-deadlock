import bpy,json
from pathlib import Path
r=bpy.data.objects['Rem_Rig'];r.data.pose_position='REST'
bpy.context.view_layer.update()
for name in ('arm_upper_L','arm_lower_L','hand_L','arm_upper_R','arm_lower_R','hand_R','spine_2','pelvis'):
 b=r.data.bones[name];print('BONE',name,list(b.head_local),list(b.tail_local),flush=True)
for o in bpy.data.collections['Invoker on Rem'].objects:
 if o.type=='MESH':
  eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh();vv=[eo.matrix_world@v.co for v in me.vertices]
  print('MODS',o.name,[(m.type,m.name) for m in o.modifiers],flush=True)
  print('MESH',o.name,len(vv),[min(v[a] for v in vv) for a in range(3)],[max(v[a] for v in vv) for a in range(3)],flush=True)
