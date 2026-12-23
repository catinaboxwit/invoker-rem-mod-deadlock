import bpy,json
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1];rig=bpy.data.objects['Rem_Rig'];mesh=bpy.data.objects['Forged_Dragon_Pillow'];scene=bpy.context.scene
rig.animation_data_clear();rig.data.pose_position='REST';bpy.context.view_layer.update()
def points():
 obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());data=obj.to_mesh();values=[obj.matrix_world@v.co for v in data.vertices];obj.to_mesh_clear();return values
rest=points();edges=[tuple(e.vertices) for e in mesh.data.edges];lengths=[(rest[a]-rest[b]).length for a,b in edges]
rig.data.pose_position='POSE';rows=[]
for action in bpy.data.actions:
 if action.name.endswith(('/melee_quick_1','/melee_quick_2','/melee_start','/melee_hit')):
  rig.animation_data_clear()
  for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
  rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
  first,last=map(round,action.frame_range)
  for frame in range(first,last+1):
   scene.frame_set(frame);values=points();ratios=[(values[a]-values[b]).length/d for (a,b),d in zip(edges,lengths) if d>.0005]
   rows.append({'action':action.name,'frame':frame,'minimum_edge_ratio':min(ratios),'maximum_edge_ratio':max(ratios)})
report={'samples':len(rows),'minimum_edge_ratio':min(r['minimum_edge_ratio'] for r in rows),'maximum_edge_ratio':max(r['maximum_edge_ratio'] for r in rows),'poses':rows,'scope':'Old pillow-weighted dragon, stock melee, edges longer than 0.5 mm.'}
(ROOT/'reports/old_dragon_deformation.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='poses'},flush=True)
