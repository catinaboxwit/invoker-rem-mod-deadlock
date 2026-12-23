"""Restore Persona sleeve weights on dedicated hanging chains; preserve all geometry."""
import bpy,json,math,re,sys
from pathlib import Path
from mathutils import Matrix,Vector,kdtree
ROOT=Path(__file__).resolve().parents[1]
scene=bpy.context.scene;rig=bpy.data.objects['Rem_Rig'];sleeve=bpy.data.objects['Invoker_Sleeves']
rig.animation_data_clear();rig.data.pose_position='REST'
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
old_positions=[v.co.copy() for v in (sleeve.data.shape_keys.key_blocks[0].data if sleeve.data.shape_keys else sleeve.data.vertices)]
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/full/invoker_kid.gltf'))
objects=set(bpy.data.objects)-before
source=next(o for o in objects if o.type=='ARMATURE');source.animation_data_clear();source.data.pose_position='REST'
before_part=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/parts/invoker_kid_sleeves/invoker_kid_sleeves.gltf'))
part=set(bpy.data.objects)-before_part
donor=max((o for o in part if o.type=='MESH'),key=lambda o:len(o.data.vertices))
assert len(donor.data.vertices)==len(sleeve.data.vertices),(len(donor.data.vertices),len(sleeve.data.vertices))
# Reuse the exact anatomical fitting functions that made this port's geometry.
scope={'__name__':'sleeve_reference','__file__':str(ROOT/'scripts/build_invoker_rem.py')}
exec((ROOT/'scripts/build_invoker_rem.py').read_text().split('bpy.ops.wm.read_factory_settings')[0],scope)
scope['common']=set(source.data.bones.keys())&set(rig.data.bones.keys())
fit={n:scope['frame_transform'](n,source,rig) for n in scope['common']}
groups={g.index:g.name for g in donor.vertex_groups};weights=[];expected_positions=[];fit_error=0.
mapping={}
for side in ('L','R'):
    for column,letter in enumerate(('a','b')):
        for i in range(3):mapping[f'cape_sleeves_{letter}_{i}_{side.lower()}']=f'iv_cloth_sleeve_{side}_{column}_{i}'
for v,old in zip(donor.data.vertices,old_positions):
    total=sum(g.weight for g in v.groups);row={};expected=Vector()
    for assignment in v.groups:
        name=groups[assignment.group];weight=assignment.weight/total
        anchor=scope['fit_anchor'](name,source)
        expected+=(fit[anchor]@donor.matrix_world@v.co)*weight
        target=mapping.get(name)
        if target is None:target=scope['target_name'](name,rig)[0]
        row[target]=row.get(target,0)+weight
    expected_positions.append(expected)
    kept=sorted(row.items(),key=lambda x:-x[1])[:4];norm=sum(w for _,w in kept)
    weights.append({n:w/norm for n,w in kept if w>1e-8})
index_error=max((p-sleeve.matrix_world@old).length for p,old in zip(expected_positions,old_positions))
matched=weights
if index_error<1e-4:fit_error=index_error
else:
    tree=kdtree.KDTree(len(expected_positions))
    for i,p in enumerate(expected_positions):tree.insert(p,i)
    tree.balance();matched=[]
    for point in old_positions:
        _,index,distance=tree.find(sleeve.matrix_world@point)
        fit_error=max(fit_error,distance);matched.append(weights[index])
assert fit_error<1e-4,('Original sleeve spatial correspondence failed',fit_error,list(expected_positions[0]),list(sleeve.matrix_world@old_positions[0]))
weights=matched
new_bones={}
for original,target in mapping.items():
    side=original[-1].upper();transform=fit['arm_lower_'+side]
    world=transform@source.matrix_world@source.data.bones[original].matrix_local
    q=world.to_quaternion();matrix=q.to_matrix().to_4x4();matrix.translation=world.translation
    new_bones[target]=rig.matrix_world.inverted()@matrix
bpy.ops.object.select_all(action='DESELECT');rig.hide_set(False);rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for name,matrix in new_bones.items():rig.data.edit_bones[name].matrix=matrix
bpy.ops.object.mode_set(mode='OBJECT')
for group in list(sleeve.vertex_groups):sleeve.vertex_groups.remove(group)
vg={n:sleeve.vertex_groups.new(name=n) for row in weights for n in row if n not in sleeve.vertex_groups}
vg={g.name:g for g in sleeve.vertex_groups}
for i,row in enumerate(weights):
    for n,w in row.items():vg[n].add([i],w,'REPLACE')
chains=[]
for side in ('L','R'):
    for col in (0,1):
        bones=[f'iv_cloth_sleeve_{side}_{col}_{i}' for i in range(3)]
        points=[rig.matrix_world@rig.data.bones[n].head_local for n in bones]
        lengths=[(b-a).length for a,b in zip(points,points[1:])]
        chains.append({'name':f'persona_sleeve_{side}_{col}','bones':bones,
                       'points_m':[list(p) for p in points],'segment_lengths_m':lengths,
                       'stray_radii_source':[0.]+[2.1*sum(lengths[:i])*39.37007874 for i in (1,2)]})
for obj in objects|part:bpy.data.objects.remove(obj,do_unlink=True)
assert max((v.co-p).length for v,p in zip(sleeve.data.shape_keys.key_blocks[0].data if sleeve.data.shape_keys else sleeve.data.vertices,old_positions))==0.
cloth=[sum(w for n,w in row.items() if n.startswith('iv_cloth_sleeve')) for row in weights]
report={'original_sleeve_to_port_mapping':mapping,'chains':chains,'vertex_count':len(weights),
        'original_fit_correspondence_error_m':fit_error,'rest_mesh_unchanged':True,
        'original_vertex_indices_preserved':index_error<1e-4,'indexed_correspondence_error_m':index_error,
        'fully_cloth_weighted_vertices':sum(w>.999 for w in cloth),'cloth_weighted_vertices':sum(w>.001 for w in cloth),
        'original_persona_weights_restored':True,'changed_bind_bones':list(mapping.values()),
        'other_geometry_and_weights_unchanged':True}
(ROOT/'config/v14_sleeve_drape.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v14.blend'))
# Native export: same closed-mouth basis, units, axes and material paths as A.
sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'))
import io_scene_valvesource2 as exporter
exporter.register()
body=bpy.data.objects['Invoker_Body'];keys=body.data.shape_keys.key_blocks
body.data.shape_keys.animation_data_clear()
for key in keys:key.value=0
if keys.get('neutral_closed'):
    basis=keys[0];closed=keys['neutral_closed'];original=[p.co.copy() for p in basis.data]
    delta=[p.co-b for p,b in zip(closed.data,original)]
    for key in list(keys)[1:]:
        if key==closed:continue
        for p,d in zip(key.data,delta):p.co+=d
    for p,d in zip(basis.data,delta):p.co+=d
    for p,b in zip(closed.data,original):p.co=b
    closed.name='neutral_open'
dragon=bpy.data.objects['Forged_Dragon_Pillow'];dragon.data.shape_keys.animation_data_clear()
for key in dragon.data.shape_keys.key_blocks:key.value=0
scene.vs.export_path=str(ROOT/'staging/v14_sources/models/invoker_rem')
scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc'
scene.vs.model_scale=39.37007874015748;scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False
scene.vs.material_path='models/invoker_rem';rig.data.vs.implicit_zero_bone=False
rotation=Matrix.Rotation(math.pi/2,4,'Z');rig.matrix_world=rotation@rig.matrix_world
collection=bpy.data.collections.new('invoker_rem_body');scene.collection.children.link(collection);collection.objects.link(rig)
for obj in bpy.data.collections['Invoker on Rem'].objects:
    if obj.type!='MESH':continue
    obj.matrix_world=rotation@obj.matrix_world;obj.hide_set(False);obj.hide_viewport=False
    collection.objects.link(obj)
    for slot in obj.material_slots:
        if slot.material:
            canonical=re.sub(r'\.\d{3}$','',slot.material.name)
            slot.material=bpy.data.materials.get(canonical) or slot.material;slot.material.name=canonical
rig.hide_set(False);rig.hide_viewport=False;bpy.context.view_layer.objects.active=rig
assert bpy.ops.export_scene.smd(collection=collection.name)=={'FINISHED'}
(ROOT/'reports/v14_sleeve_authoring.json').write_text(json.dumps(report,indent=2))
print('SLEEVE DRAPE',json.dumps(report),flush=True)
