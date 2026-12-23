"""Export DMX authoring sources; does not compile or publish a game mod."""
import json
import math
import hashlib
import re
import sys
from pathlib import Path
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'))
import io_scene_valvesource2 as exporter
exporter.register()
scene=bpy.context.scene
OUT=ROOT/'staging/content/models/invoker_rem'
OUT.mkdir(parents=True,exist_ok=True)
scene.vs.export_path=str(OUT)
scene.vs.export_format='DMX'
scene.vs.dmx_encoding='9'
scene.vs.dmx_format='22_modeldoc'
scene.vs.model_scale=39.37007874015748
scene.vs.up_axis='Z'
scene.vs.forward_parity='+X'
scene.vs.bone_swap_forward_axis=False
scene.vs.material_path='models/invoker_rem'
rig=bpy.data.objects['Rem_Rig']
rig.animation_data_clear()
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
rig.data.pose_position='REST'
rig.data.vs.implicit_zero_bone=False
for bone in rig.data.bones:
    if bone.name.startswith('$cloth_'):bone.name=bone.name.replace('$cloth_','_cloth_',1)
body=bpy.data.objects['Invoker_Body']
dragon=bpy.data.objects.get('Forged_Dragon_Pillow')
if dragon and dragon.data.shape_keys:
    dragon.data.shape_keys.animation_data_clear()
    for key in dragon.data.shape_keys.key_blocks:key.value=0
body.data.shape_keys.animation_data_clear()
for key in body.data.shape_keys.key_blocks:key.value=0
# Give the native model the requested closed-mouth resting geometry even
# before a runtime facial graph is connected. Invert this one control so the
# complete original deformation range remains representable.
shape_keys=body.data.shape_keys.key_blocks
closed=shape_keys.get('neutral_closed')
if closed:
    basis=shape_keys[0]
    old_basis=[p.co.copy() for p in basis.data]
    delta=[p.co-old for p,old in zip(closed.data,old_basis)]
    for key in list(shape_keys)[1:]:
        if key==closed:continue
        for point,change in zip(key.data,delta):point.co+=change
    for point,change in zip(basis.data,delta):point.co+=change
    for point,old in zip(closed.data,old_basis):point.co=old
    closed.name='neutral_open'
bpy.context.view_layer.update()
groups=[('invoker_rem_body',rig,[o for o in bpy.data.collections['Invoker on Rem'].objects if o.type=='MESH'])]
# The exporter recenters a parentless object's top-parent translation.
# Bake runtime prop transforms into vertices so their bind offsets survive.
for mesh in groups[0][2]:
    if mesh.name.startswith('Runtime_Orb_'):
        matrix=mesh.matrix_world.copy()
        mesh.parent=None
        mesh.data.transform(matrix)
        mesh.matrix_world=Matrix.Identity(4)
props=bpy.data.collections['Quas Wex Exort - animated candle replacement']
for orb in ('Quas','Wex','Exort'):
    arm=bpy.data.objects['Orb_'+orb+'_Rig']
    meshes=[o for o in props.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==arm for m in o.modifiers)]
    groups.append(('orb_'+orb.lower(),arm,meshes))
group_info=[{'file':n+'.dmx','bones':len(a.data.bones),'meshes':[m.name for m in ms],'armature':a.name} for n,a,ms in groups]
materials={}
for info in group_info:
    # The exporter restores its temporary scene through undo; reacquire RNA
    # objects after each call instead of retaining invalidated references.
    scene=bpy.context.scene
    name=Path(info['file']).stem
    arm=bpy.data.objects[info['armature']]
    meshes=[bpy.data.objects[n] for n in info['meshes']]
    if name.startswith('orb_'):
        anchor_inverse=bpy.data.objects['Orb_Claw_Anchor'].matrix_world.inverted()
        mesh_world={o.name:anchor_inverse@o.matrix_world for o in meshes}
        arm_world=anchor_inverse@arm.matrix_world
        arm.parent=None
        arm.matrix_world=arm_world
        for mesh in meshes:
            mesh.parent=None
            mesh.matrix_world=mesh_world[mesh.name]
    # glTF uses a different world-forward convention than the native Rem DMX.
    # Preserve bone-local axes and rotate the entire source as one unit.
    native_rotation=Matrix.Rotation(math.pi/2,4,'Z')
    mesh_world={o.name:native_rotation@o.matrix_world for o in meshes}
    arm.matrix_world=native_rotation@arm.matrix_world
    uniform_scale=sum(arm.scale)/3
    arm.scale=(uniform_scale,)*3
    for mesh in meshes:mesh.matrix_world=mesh_world[mesh.name]
    collection=bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    arm.hide_set(False)
    arm.hide_viewport=False
    arm.data.vs.implicit_zero_bone=False
    collection.objects.link(arm)
    for obj in meshes:
        obj.hide_set(False)
        obj.hide_viewport=False
        collection.objects.link(obj)
        for slot in obj.material_slots:
            if slot.material:
                canonical=re.sub(r'\.\d{3}$','',slot.material.name)
                existing=bpy.data.materials.get(canonical)
                if existing:slot.material=existing
                else:slot.material.name=canonical
        for mat in obj.data.materials:
            if not mat or mat.name in materials:continue
            entries=[]
            for node in mat.node_tree.nodes:
                if node.type!='TEX_IMAGE' or not node.image:continue
                image=node.image
                source=Path(bpy.path.abspath(image.filepath))
                raw=bytes(image.packed_file.data) if image.packed_file else source.read_bytes()
                suffix='.png' if raw.startswith(b'\x89PNG') else source.suffix
                target=ROOT/'staging/content/materials/models/invoker_rem/textures'/(hashlib.sha256(raw).hexdigest()[:12]+suffix)
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
                entries.append({'name':image.name,'source_path':image.filepath,'staged_texture':str(target.relative_to(ROOT/'staging/content')).replace('\\','/')})
            materials[mat.name]=entries
    result=bpy.ops.export_scene.smd(collection=name)
    assert result=={'FINISHED'},(name,result)
    assert (OUT/(name+'.dmx')).exists(),name
    print('NATIVE SOURCE EXPORTED',name,flush=True)
metadata={'status':'uncompiled authoring handoff','unit_scale':39.37007874015748,
          'native_morph_remap':{'neutral_open':'1 - neutral_closed'},'native_default':'Closed-mouth resting geometry baked into the mesh basis; original authoring scene unchanged.',
          'bone_axis_conversion':'Preserve imported Rem bone axes; compare with original Rem DMX before compile acceptance.',
          'groups':group_info,
          'materials':materials,'remaining':['Material and eye shader authoring/compile','Default flex weights and controller rules in Source 2',
              'Separate orb attachment and animation integration','Animation graph routing for custom body and facial motion',
              'Compiled model inspection (native skeleton source audited separately)','Ragdoll/camera/attachment validation','In-game tests and VPK build']}
(ROOT/'staging/native_source_manifest.json').write_text(json.dumps(metadata,indent=2))
print('NATIVE SOURCE EXPORT COMPLETE',flush=True)
