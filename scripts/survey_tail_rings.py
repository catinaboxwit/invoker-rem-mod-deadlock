import bpy,json
from mathutils import Vector
m=bpy.data.objects['Forged_Dragon_Pillow'];r=bpy.data.objects['Rem_Rig'];c=json.load(open('config/runtime_dragon_drag.json'));d=json.load(open('reports/dragon_tail_v5_weights.json'))
for j in (0,1,10,30,38,39,40):
 ids=d['rings'][j];p=sum((m.matrix_world@m.data.vertices[i].co for i in ids),Vector())/len(ids);name=c['skin_deform_order'][j];bone=r.data.bones[name];b=r.matrix_world@bone.matrix_local
 print(j,name,'center',list(p),'bonePos',list(b.translation),'offset',list(p-b.translation),'length', (p-b.translation).length,flush=True)
 for i in ids[:1]:print('weights',[(m.vertex_groups[g.group].name,g.weight) for g in m.data.vertices[i].groups],flush=True)
