import bpy,json
from collections import Counter
m=bpy.data.objects['Forged_Dragon_Pillow'];r=bpy.data.objects['Rem_Rig'];c=json.load(open('config/history/runtime_dragon_drag_v4.json'));r.data.pose_position='REST'
tail={v.index for v in m.data.vertices if any(m.vertex_groups[g.group].name!='iv_drag_tail0' and g.weight>1e-7 for g in v.groups)}
faces=[p for p in m.data.polygons if any(i in tail for i in p.vertices)]
boundary=sorted({i for p in faces for i in p.vertices if i not in tail});base=r.matrix_world@r.data.bones['iv_drag_tail0'].head_local
print('tail',len(tail),'tailfaces',len(faces),'boundary',len(boundary),flush=True)
for i in boundary:print(i,list(m.matrix_world@m.data.vertices[i].co),'distance',(m.matrix_world@m.data.vertices[i].co-base).length,flush=True)
