import bpy,json
from collections import Counter
m=bpy.data.objects['Forged_Dragon_Pillow'];c=json.load(open('config/runtime_dragon_drag.json'));n=c['skin_bones'];hist=Counter();bad=[]
for v in m.data.vertices:
 w=[(n.index(m.vertex_groups[g.group].name),g.weight) for g in v.groups if g.weight>1e-6]
 spread=max(i for i,_ in w)-min(i for i,_ in w);hist[spread]+=1
 if spread>1:bad.append((v.index,w))
print('WEIGHT SPANS',hist,'examples',bad[:8],flush=True)
