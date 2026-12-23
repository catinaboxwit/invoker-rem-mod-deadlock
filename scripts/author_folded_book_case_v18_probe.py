"""Closed rigid Persona tome using Rem & Relaxation's suitcase bind/handle."""
import bpy,json,math,re,sys
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
# Reuse the tested orb snapshot/hand anchor setup, before any prop rig edits.
prefix=(ROOT/'scripts/author_book_drag_v18.py').read_text().split("old=bpy.data.objects['Forged_Dragon_Pillow']")[0]
exec(prefix,globals())
old=bpy.data.objects['Forged_Dragon_Pillow'];collection.objects.unlink(old);old.hide_render=True;old.hide_viewport=True
rig.animation_data_clear();rig.data.pose_position='REST'
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
path=ROOT/'assets/v18_reference/rem_relaxation/suitcase_hero.gltf';d=json.loads(path.read_text())
for n in d['nodes']:
 if 'mesh' in n:n['name']='reference_'+n['name'].split('.')[-1]
short=path.with_name('suitcase_hero_short.gltf');short.write_text(json.dumps(d))
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(short));reference=set(bpy.data.objects)-before
case_rig=next(o for o in reference if o.type=='ARMATURE');case_rig.animation_data_clear();case_rig.data.pose_position='REST'
case=next(o for o in reference if o.type=='MESH' and o.name=='reference_pillow')
case_body=case_rig.matrix_world@case_rig.data.bones['pillow_1'].matrix_local;case_grip=case_rig.matrix_world@case_rig.data.bones['pillow_0'].matrix_local
target_body=rig.matrix_world@rig.data.bones['pillow_1'].matrix_local;target_grip=rig.matrix_world@rig.data.bones['pillow_0'].matrix_local
groups={g.index:g.name for g in case.vertex_groups}
def weight(v,name):return sum(g.weight for g in v.groups if groups[g.group]==name)
body_points=[case_body.inverted()@case.matrix_world@v.co for v in case.data.vertices if weight(v,'pillow_1')>.99]
lo=Vector(tuple(min(v[i] for v in body_points) for i in range(3)));hi=Vector(tuple(max(v[i] for v in body_points) for i in range(3)));case_center=(lo+hi)/2;case_size=hi-lo
# Retain the suitcase's actual grip geometry as a burgundy bookmark loop.
selected=[p for p in case.data.polygons if all(weight(case.data.vertices[i],'pillow_0')>.45 for i in p.vertices)]
assert selected,'Suitcase grip surface not found'
used=sorted({i for p in selected for i in p.vertices});remap={v:i for i,v in enumerate(used)}
handle_mesh=bpy.data.meshes.new('Suitcase_reference_bookmark_grip')
handle_mesh.from_pydata([target_grip@case_grip.inverted()@case.matrix_world@case.data.vertices[i].co for i in used],[],[[remap[i] for i in p.vertices] for p in selected]);handle_mesh.update();uv=handle_mesh.uv_layers.new(name='UVMap')
for a,b in zip(handle_mesh.polygons,selected):
 for i,j in zip(a.loop_indices,b.loop_indices):uv.data[i].uv=case.data.uv_layers.active.data[j].uv
material=bpy.data.materials.new('invoker_bookmark');material.diffuse_color=(.24,.025,.08,1);material.use_nodes=True;shader=material.node_tree.nodes.get('Principled BSDF');shader.inputs['Base Color'].default_value=(.24,.025,.08,1);shader.inputs['Roughness'].default_value=.8;handle_mesh.materials.append(material)
handle=bpy.data.objects.new('Large_Bookmark_Grip',handle_mesh);collection.objects.link(handle);handle.vertex_groups.new(name='pillow_0').add(list(range(len(used))),1.,'REPLACE');handle.modifiers.new('Reference suitcase grip','ARMATURE').object=rig
for o in reference:bpy.data.objects.remove(o,do_unlink=True)

before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/parts/invoker_kid_book/invoker_kid_book.gltf'));objects=set(bpy.data.objects)-before
arm=next(o for o in objects if o.type=='ARMATURE');arm.animation_data_clear();arm.data.pose_position='POSE';donor=max((o for o in objects if o.type=='MESH' and not o.name.startswith('Icosphere')),key=lambda o:len(o.data.vertices))
# Fold both leaf assemblies around the book spine into the same half-space.
for name,angle in [('page_r',-math.pi/2),('page_l',math.pi/2)]:
 p=arm.pose.bones[name];m=arm.matrix_world@p.matrix;pivot=m.translation.copy();rot=Matrix.Translation(pivot)@Matrix.Rotation(angle,4,'Y')@Matrix.Translation(-pivot);p.matrix=arm.matrix_world.inverted()@rot@m
 bpy.context.view_layer.update()
e=donor.evaluated_get(bpy.context.evaluated_depsgraph_get());data=e.to_mesh();points=[e.matrix_world@v.co for v in data.vertices]
a=Vector(tuple(min(p[i] for p in points) for i in range(3)));b=Vector(tuple(max(p[i] for p in points) for i in range(3)));size=b-a;center=(a+b)/2
source_axes=sorted(range(3),key=lambda i:size[i],reverse=True);target_axes=sorted(range(3),key=lambda i:case_size[i],reverse=True)
uniform=min(case_size[target_axes[i]]/size[source_axes[i]] for i in (0,1))*.98
factors=[uniform,uniform,min(uniform,case_size[target_axes[2]]/size[source_axes[2]])]
def fitted(p):
 q=Vector((0,0,0))
 for rank,(s,t) in enumerate(zip(source_axes,target_axes)):q[t]=(p[s]-center[s])*factors[rank]
 return target_body@(q+case_center)
book_mesh=bpy.data.meshes.new('Closed_Persona_Book_mesh');book_mesh.from_pydata([fitted(p) for p in points],[],[list(p.vertices) for p in data.polygons]);book_mesh.update();uv=book_mesh.uv_layers.new(name='UVMap')
for dst,src in zip(uv.data,data.uv_layers.active.data):dst.uv=src.uv
book_mesh.materials.append(donor.material_slots[0].material);book_mesh.materials[0].name='invoker_kid_book'
for p in book_mesh.polygons:p.use_smooth=True
e.to_mesh_clear();book=bpy.data.objects.new('Dragged_Persona_Book',book_mesh);collection.objects.link(book)
book.vertex_groups.new(name='pillow_1').add(list(range(len(book_mesh.vertices))),1.,'REPLACE');book.modifiers.new('Reference rigid suitcase body','ARMATURE').object=rig
for o in objects:bpy.data.objects.remove(o,do_unlink=True)
report={'mode':'suitcase_static_book','reference_vpk':r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\addons\pak12_dir.vpk',
 'reference_mod':'Rem & Relaxation','book_vertices':len(book_mesh.vertices),'book_rigid_bone':'pillow_1','grip_bone':'pillow_0',
 'bookmark_bones':[],'grip_vertices':len(used),'case_body_local_bounds_m':[list(lo),list(hi)],'case_body_dimensions_m':list(case_size),
 'closed_book_source_bounds_m':[list(a),list(b)],'closed_book_uniform_cover_scale':uniform,'held_orbs':orb_records,
 'hero_bones':len(rig.data.bones),'original_suitcase_grip_geometry_reused':True,'native_tether_physics_removed':True,'helper_attached_stays_hidden':True}
(ROOT/'config/v18_book_authoring.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_book_drag_v18.blend'))
export=(ROOT/'scripts/author_book_drag_v18.py').read_text().split('# Preserve the closed-mouth native basis')[1]
exec('# Preserve the closed-mouth native basis'+export,globals())
