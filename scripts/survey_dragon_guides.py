import bpy,json
from pathlib import Path
r=bpy.data.objects['Rem_Rig']; ids=json.loads(Path('config/runtime_skeleton_expected.json').read_text())['bone_ids']
w={o.vertex_groups[g.group].name for o in bpy.data.collections['Invoker on Rem'].objects if o.type=='MESH' for v in o.data.vertices for g in v.groups if g.weight>1e-7}
for n in ids:
 b=r.data.bones[n]
 if n not in w and b.parent:
  d=(b.head_local-b.parent.head_local).length
  if d>.01:print(n,round(d,4),flush=True)
