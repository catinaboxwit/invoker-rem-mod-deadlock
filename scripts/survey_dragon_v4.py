import bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
rig=bpy.data.objects['Rem_Rig'];rig.animation_data_clear();rig.data.pose_position='REST';bpy.context.view_layer.update()
def bounds(o,ids=None):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();p=[e.matrix_world@v.co for v in m.vertices if ids is None or v.index in ids];e.to_mesh_clear()
 return {'min':[min(v[i] for v in p) for i in range(3)],'max':[max(v[i] for v in p) for i in range(3)],'center':[sum(v[i] for v in p)/len(p) for i in range(3)]}
used={o.vertex_groups[g.group].name for o in bpy.data.collections['Invoker on Rem'].objects if o.type=='MESH' for v in o.data.vertices for g in v.groups if g.weight>.00001}
skel=json.loads((ROOT/'config/runtime_skeleton_expected.json').read_text())['bone_ids']
print('UNUSED AG2',[n for n in skel if n not in used],flush=True)
mesh=bpy.data.objects['Forged_Dragon_Pillow'];ids={v.index for v in mesh.data.vertices if all(mesh.vertex_groups[g.group].name=='iv_drag_tail0' for g in v.groups if g.weight>1e-8)}
result={'dragon_body':bounds(mesh,ids),'dragon_all':bounds(mesh)}
old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/rem/gltf/familiar_wip.gltf'))
objects=set(bpy.data.objects)-old
pillow=next(o for o in objects if o.type=='MESH' and '.pillow' in o.name and 'balloon' not in o.name)
result['pillow']=bounds(pillow)
result['grip']=list(rig.matrix_world@rig.data.bones['pillow_0'].head_local)
print('FIT',json.dumps(result),flush=True);(ROOT/'reports/dragon_v4_fit_reference.json').write_text(json.dumps(result,indent=2))
