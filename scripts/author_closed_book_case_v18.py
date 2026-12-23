"""Closed rigid Persona tome using Rem & Relaxation's suitcase bind/handle."""
import bpy,json,math,re,sys,struct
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
# Use the original inverse-bind matrices, not Blender's display-bone axes.
# Added suitcase jiggle children change Blender's automatic bone orientations.
node=next(n for n in d['nodes'] if n.get('name')=='reference_pillow');skin=d['skins'][node['skin']]
joint_names=[d['nodes'][j]['name'] for j in skin['joints']];acc=d['accessors'][skin['inverseBindMatrices']];view=d['bufferViews'][acc['bufferView']]
blob=(path.parent/d['buffers'][view['buffer']]['uri']).read_bytes();offset=view.get('byteOffset',0)+acc.get('byteOffset',0)
def bind(name):
 values=struct.unpack_from('<16f',blob,offset+joint_names.index(name)*view.get('byteStride',64));m=Matrix([[values[c*4+r] for c in range(4)] for r in range(4)])
 return case.matrix_world@m.inverted()
case_body=bind('pillow_1');case_grip=bind('pillow_0');target_body=case_body;target_grip=case_grip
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
# The suitcase's rigid cover panels form the closed book's outer shell.
# Keep their original bevels/grip footprint, open three edge bands for pages,
# and project the Persona leather-cover atlas onto the panels.
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/parts/invoker_kid_book/invoker_kid_book.gltf'));objects=set(bpy.data.objects)-before
donor=max((o for o in objects if o.type=='MESH' and not o.name.startswith('Icosphere')),key=lambda o:len(o.data.vertices));cover_material=donor.material_slots[0].material;cover_material.name='invoker_kid_book'
axes=sorted(range(3),key=lambda i:case_size[i]);thin,width,long=axes
local=[case_body.inverted()@case.matrix_world@v.co for v in case.data.vertices]
normal_matrix=(case_body.inverted()@case.matrix_world).to_3x3().inverted().transposed()
faces=[]
for poly in case.data.polygons:
 if not all(weight(case.data.vertices[i],'pillow_1')>.99 for i in poly.vertices):continue
 n=(normal_matrix@poly.normal).normalized();c=sum((local[i] for i in poly.vertices),Vector())/len(poly.vertices)
 if abs(n[thin])>.2 or c[width]<lo[width]+case_size[width]*.04:faces.append(poly)
used_cover=sorted({i for p in faces for i in p.vertices});index={v:i for i,v in enumerate(used_cover)}
def shell_point(q):
 q=q.copy();q[thin]=case_center[thin]+(q[thin]-case_center[thin])*.55;return target_body@q
book_mesh=bpy.data.meshes.new('Closed_Persona_Book_mesh');book_mesh.from_pydata([shell_point(local[i]) for i in used_cover],[],[[index[i] for i in p.vertices] for p in faces]);book_mesh.update();uv=book_mesh.uv_layers.new(name='UVMap')
for poly in book_mesh.polygons:
 for loop in poly.loop_indices:
  q=local[used_cover[book_mesh.loops[loop].vertex_index]];u=(q[width]-lo[width])/case_size[width];v=(q[long]-lo[long])/case_size[long]
  uv.data[loop].uv=(.377+u*.233,.0156+v*.3438)
book_mesh.materials.append(cover_material)
for poly in book_mesh.polygons:poly.use_smooth=True
book=bpy.data.objects.new('Dragged_Persona_Book',book_mesh);collection.objects.link(book);book.vertex_groups.new(name='pillow_1').add(list(range(len(book_mesh.vertices))),1.,'REPLACE');book.modifiers.new('Reference rigid suitcase body','ARMATURE').object=rig
# Solid page block, completely enclosed by the front/back covers and spine.
page_size=case_size.copy();page_size[thin]*=.45;page_size[width]*=.94;page_size[long]*=.94
verts=[]
for x,y,z in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)):
 q=case_center+Vector((x*page_size.x/2,y*page_size.y/2,z*page_size.z/2));verts.append(target_body@q)
page_mesh=bpy.data.meshes.new('Closed_book_pages_mesh');page_mesh.from_pydata(verts,[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);page_mesh.update();uv=page_mesh.uv_layers.new(name='UVMap')
for poly in page_mesh.polygons:
 for j,loop in enumerate(poly.loop_indices):
  # Original Persona page-edge strip from the tome texture, tiled per side.
  uv.data[loop].uv=(.003+(j in (1,2))*.33,.933+(j in (2,3))*.055)
page_mesh.materials.append(cover_material)
pages=bpy.data.objects.new('Closed_Book_Page_Block',page_mesh);collection.objects.link(pages);pages.vertex_groups.new(name='pillow_1').add(list(range(8)),1.,'REPLACE');pages.modifiers.new('Rigid pages','ARMATURE').object=rig
for o in reference|objects:bpy.data.objects.remove(o,do_unlink=True)
a=lo;b=hi;uniform=1.
report={'mode':'suitcase_static_book','reference_vpk':r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\addons\pak12_dir.vpk',
 'reference_mod':'Rem & Relaxation','book_vertices':len(book_mesh.vertices),'book_rigid_bone':'pillow_1','grip_bone':'pillow_0',
 'bookmark_bones':[],'grip_vertices':len(used),'case_body_local_bounds_m':[list(lo),list(hi)],'case_body_dimensions_m':list(case_size),
 'reference_body_bind_world':[list(row) for row in case_body],
 'closed_book_source_bounds_m':[list(a),list(b)],'closed_book_uniform_cover_scale':uniform,'held_orbs':orb_records,
 'hero_bones':len(rig.data.bones),'original_suitcase_grip_geometry_reused':True,'original_suitcase_cover_panels_reused':True,'closed_page_block':True,'reference_depth_scale':.55,'native_tether_physics_removed':True,'helper_attached_stays_hidden':True}
(ROOT/'config/v18_book_authoring.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_book_drag_v18.blend'))
export=(ROOT/'scripts/author_book_drag_v18.py').read_text().split('# Preserve the closed-mouth native basis')[1]
exec('# Preserve the closed-mouth native basis'+export,globals())
