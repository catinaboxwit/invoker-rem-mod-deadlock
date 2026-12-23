"""Isolate Tidehunter's left arm, hand, offhand fish and original physics."""
import bpy,bmesh,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from facial_data import parse_kv3
def load(path):
    old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/path))
    objects=set(bpy.data.objects)-old
    return next(o for o in objects if o.type=='ARMATURE'),objects
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
rig,objects=load('assets/tidehunter/reference/tidehunter.gltf')
rig.name='Tidehunter_LeftArm_Rig'
keep={b.name for b in rig.data.bones if b.name in ('clavicle_L','bicep_L','elbow_L','wrist_L','offhand_weapon') or b.name.startswith('fish_') or b.name.endswith('_L') and b.name.startswith(('thumb_','index_','mid_'))}
for name in list(keep):
    parent=rig.data.bones[name].parent
    while parent:keep.add(parent.name);parent=parent.parent
body=max((o for o in objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
arm=body.copy();arm.data=body.data.copy();arm.name='Tidehunter_LeftArm_Hand'
bpy.context.scene.collection.objects.link(arm)
left={g.index for g in arm.vertex_groups if g.name in keep and g.name not in ('root1','spine1','spine2','spine3')}
allowed={v.index for v in arm.data.vertices if sum(g.weight for g in v.groups if g.group in left)>.15}
mesh=bmesh.new();mesh.from_mesh(arm.data);mesh.verts.ensure_lookup_table()
bmesh.ops.delete(mesh,geom=[v for v in mesh.verts if v.index not in allowed],context='VERTS')
mesh.to_mesh(arm.data);mesh.free()
fish_rig,fish_objects=load('assets/tidehunter/fish/tidehunter_fish.gltf')
alignment=rig.matrix_world@rig.data.bones['offhand_weapon'].matrix_local@(fish_rig.matrix_world@fish_rig.data.bones['offhand_weapon'].matrix_local).inverted()
fish=next(o for o in fish_objects if o.type=='MESH');fish.name='Tidehunter_Dragged_Fish'
matrix=alignment@fish.matrix_world;fish.parent=rig;fish.matrix_world=matrix
for modifier in fish.modifiers:
    if modifier.type=='ARMATURE':modifier.object=rig
for obj in (objects|fish_objects)-{rig,fish}:bpy.data.objects.remove(obj,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT');rig.hide_set(False);rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for bone in list(rig.data.edit_bones):
    if bone.name not in keep:rig.data.edit_bones.remove(bone)
bpy.ops.object.mode_set(mode='OBJECT')
for action in bpy.data.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in list(bag.fcurves):
                    match=re.match(r'pose\.bones\["([^"]+)"\]',curve.data_path)
                    if match and match.group(1) not in keep:bag.fcurves.remove(curve)
for bone in rig.data.bones:bone.hide=False
rig.show_in_front=True
idle=next((s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips if s.action.name=='idle_anim')
for t in rig.animation_data.nla_tracks:t.mute=True
rig.animation_data.action,rig.animation_data.action_slot=idle
bpy.context.scene.frame_set(0)
text=(ROOT/'reports/tidehunter_physics.txt').read_text(encoding='utf-8-sig').split('--- Data for block "PHYS" ---')[1]
fe=parse_kv3(re.sub(r'#\[.*?\]','[]',text,flags=re.S))['m_pFeModel']
out=ROOT/'assets/tidehunter/extracted';out.mkdir(exist_ok=True)
(out/'tidehunter_original_physics.json').write_text(json.dumps(fe,indent=2))
reference={'source':'models/heroes/tidehunter/tidehunter.vmdl_c','prop':'models/heroes/tidehunter/tidehunter_fish.vmdl_c',
    'arm_bones':sorted(keep),'left_arm_vertices':len(arm.data.vertices),'fish_vertices':len(fish.data.vertices),
    'fish_physics_indices':[i for i,n in enumerate(fe['m_CtrlName']) if n.startswith('fish_')],
    'note':'Fish is the left offhand. Anchor/hook is the right hand. Exported animation tracks do not bake live FeModel physics.'}
(ROOT/'reports/tidehunter_extraction.json').write_text(json.dumps(reference,indent=2))
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'tidehunter_left_arm_and_fish.blend'))
bpy.ops.object.select_all(action='DESELECT')
for obj in (rig,arm,fish):obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/'tidehunter_left_arm_and_fish.glb'),export_format='GLB',use_selection=True,export_animations=True)
print('EXTRACTED LEFT ARM AND FISH',json.dumps(reference),flush=True)
