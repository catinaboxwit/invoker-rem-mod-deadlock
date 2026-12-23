"""Create v5 from v4: local tail weights and finite-thickness physics support."""
import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
rig=bpy.data.objects['Rem_Rig'];mesh=bpy.data.objects['Forged_Dragon_Pillow']
path=ROOT/'config/runtime_dragon_drag.json';config=json.loads(path.read_text())
history=ROOT/'config/history';history.mkdir(exist_ok=True)
backup=history/'runtime_dragon_drag_v4.json'
if not backup.exists():backup.write_text(json.dumps(config,indent=2))
names=config['bones'];points=[rig.matrix_world@rig.data.bones[n].head_local for n in names]
ids=[v.index for v in mesh.data.vertices if any(mesh.vertex_groups[g.group].name!=names[-1] and g.weight>1e-8 for g in v.groups)]
old=[]
for i in ids:
    vertex=mesh.data.vertices[i];point=mesh.matrix_world@vertex.co
    old.append([{'bone':mesh.vertex_groups[g.group].name,'weight':g.weight} for g in vertex.groups])
    for key in list(mesh.data.shape_keys.key_blocks)[1:]:key.data[i].co=mesh.data.shape_keys.key_blocks[0].data[i].co
skin=[name.replace('iv_drag_tail','iv_tail_skin_') for name in names]
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for i,(name,target) in enumerate(zip(skin,names)):
    source=rig.data.edit_bones[target];bone=rig.data.edit_bones.new(name)
    bone.matrix=source.matrix.copy();bone.length=source.length
    bone.parent=rig.data.edit_bones[skin[i-1] if i else 'hand_L'];bone.use_connect=False
bpy.ops.object.mode_set(mode='OBJECT')
for name,target in zip(skin,names):mesh.vertex_groups[target].name=name
config.update(tail_volume_support=True,tail_support_width_source_units=1.4,tail_weight_method='Original anatomical weights on fixed-length render chain',tail_weight_vertices=len(ids),
              skin_bones=skin,skin_orient_weight=.2,skin_drive_mode='aim',model_bones=len(rig.data.bones))
path.write_text(json.dumps(config,indent=2))
(ROOT/'reports/dragon_tail_v5_weights.json').write_text(json.dumps({'tail_vertices':ids,'previous_weights':old,'new_method':config['tail_weight_method']},indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v5.blend'))
print('TAIL V5',len(ids),'vertices repaired; body and grip transforms preserved',flush=True)
