"""Rigid Persona book, volumetric bookmark tether, held hand-clearance orb snapshot."""
import bpy,json,math,re,sys
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());scene=bpy.context.scene
rig=bpy.data.objects['Rem_Rig'];collection=bpy.data.collections['Invoker on Rem'];world=rig.matrix_world.copy()
rig.animation_data_clear();rig.animation_data_create();action=bpy.data.actions['Invoker_Idle_Claw_Orbs'];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
rig.data.pose_position='POSE';scene.frame_set(0);bpy.context.view_layer.update()
# Extra native-simulation bones must begin at bind, not an old guide bake.
for p in rig.pose.bones:
 if p.name.startswith(('iv_tail_','iv_drag_','iv_guard_')):p.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
hand_delta=world@rig.pose.bones['hand_L'].matrix@rig.data.bones['hand_L'].matrix_local.inverted()@world.inverted()
handR_delta=world@rig.pose.bones['hand_R'].matrix@rig.data.bones['hand_R'].matrix_local.inverted()@world.inverted()
old_tail=json.loads((ROOT/'config/v15_native_tail.json').read_text());order=[old_tail['render_chain'][i] for i in range(0,41,5)]
grip=hand_delta@Vector(old_tail['points_m'][0]);book_center=Vector((grip.x+.025,grip.y+.20,.035));hinge=book_center+Vector((0,-.08,.04))
points=[]
for i in range(9):
 t=i/8;points.append(grip.lerp(hinge,t)+Vector((.025*math.sin(math.pi*t),.045*math.sin(math.pi*t),-.035*math.sin(math.pi*t))))
rest_points=[hand_delta.inverted()@p for p in points]
frames=[]
for i,p in enumerate(points):
 if i==8:m=Matrix.Identity(4)
 else:m=(points[i+1]-p).to_track_quat('Y','Z').to_matrix().to_4x4()
 m.translation=p;frames.append(world.inverted()@hand_delta.inverted()@m)
# Snapshot the existing, individually animated source orb meshes at their
# hand-attached placement; bind to the real hand instead of balloon controls.
orb_records=[];graph=bpy.context.evaluated_depsgraph_get()
props=bpy.data.collections['Quas Wex Exort - animated candle replacement']
for orb in ('Quas','Wex','Exort'):
 arm=bpy.data.objects['Orb_'+orb+'_Rig']
 source=next(o for o in props.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==arm for m in o.modifiers))
 e=source.evaluated_get(graph);data=e.to_mesh();mesh=bpy.data.meshes.new('Held_'+orb+'_mesh')
 mesh.from_pydata([handR_delta.inverted()@e.matrix_world@v.co for v in data.vertices],[],[list(p.vertices) for p in data.polygons]);mesh.update()
 uv=mesh.uv_layers.new(name='UVMap')
 for a,b in zip(uv.data,data.uv_layers.active.data):a.uv=b.uv
 for material in data.materials:mesh.materials.append(material)
 for p in mesh.polygons:p.use_smooth=True
 e.to_mesh_clear()
 obj=bpy.data.objects.new('Held_Orb_'+orb,mesh);collection.objects.link(obj)
 obj.vertex_groups.clear();g=obj.vertex_groups.new(name='hand_R');g.add(list(range(len(mesh.vertices))),1.,'REPLACE')
 obj.modifiers.new('Hand anchor','ARMATURE').object=rig
 orb_records.append({'name':obj.name,'vertices':len(mesh.vertices)})
old=bpy.data.objects['Forged_Dragon_Pillow'];collection.objects.unlink(old);old.hide_render=True;old.hide_viewport=True
rig.animation_data_clear();rig.data.pose_position='REST'
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
bpy.ops.object.select_all(action='DESELECT');rig.hide_set(False);rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for i,name in enumerate(order):
 b=rig.data.edit_bones[name];b.parent=rig.data.edit_bones[order[i-1] if i else 'hand_L'];b.use_connect=False;b.matrix=frames[i];b.length=.012
bpy.ops.object.mode_set(mode='OBJECT')
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/parts/invoker_kid_book/invoker_kid_book.gltf'));imported=set(bpy.data.objects)-before
donor=max((o for o in imported if o.type=='MESH' and not o.name.startswith('Icosphere')),key=lambda o:len(o.data.vertices))
source_points=[donor.matrix_world@v.co for v in donor.data.vertices];lo=Vector(tuple(min(p[i] for p in source_points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in source_points) for i in range(3)))
center=(lo+hi)/2;scale=.50/max(hi-lo)
book_mesh=donor.data.copy();flip=Matrix.Rotation(math.pi,4,'X')
for v,p in zip(book_mesh.vertices,source_points):v.co=hand_delta.inverted()@(book_center+(flip@(p-center))*scale)
book=bpy.data.objects.new('Dragged_Persona_Book',book_mesh);collection.objects.link(book)
book.vertex_groups.new(name=order[-1]).add(list(range(len(book_mesh.vertices))),1.,'REPLACE');book.modifiers.new('Rigid book body','ARMATURE').object=rig
book_mesh.materials[0].name='invoker_kid_book'
for o in imported:bpy.data.objects.remove(o,do_unlink=True)
# Solid wide ribbon with one rigid cross-section per simulated station. All
# book vertices use the final body bone; no tether bend deforms the covers.
verts=[];polys=[];owners=[];centers=[points[0]+(points[0]-points[1]).normalized()*.04]+points
for i,p in enumerate(centers):
 for x,z in ((-.023,-.002),(.023,-.002),(.023,.002),(-.023,.002)):
  verts.append(hand_delta.inverted()@(p+Vector((x,0,z))));owners.append(order[max(0,i-1)])
for i in range(len(centers)-1):
 for j in range(4):polys.append((i*4+j,i*4+(j+1)%4,(i+1)*4+(j+1)%4,(i+1)*4+j))
polys.extend([(3,2,1,0),tuple(range((len(centers)-1)*4,len(centers)*4))])
mesh=bpy.data.meshes.new('Thick_bookmark_mesh');mesh.from_pydata(verts,[],polys);mesh.update();uv=mesh.uv_layers.new(name='UVMap')
for face in mesh.polygons:
 for loop in face.loop_indices:uv.data[loop].uv=(loop%2,(loop//4)/(len(centers)-1))
material=bpy.data.materials.new('invoker_bookmark');material.diffuse_color=(.24,.025,.08,1);mesh.materials.append(material)
bookmark=bpy.data.objects.new('Large_Bookmark_Grip',mesh);collection.objects.link(bookmark)
for name in order:
 ids=[i for i,n in enumerate(owners) if n==name]
 if ids:bookmark.vertex_groups.new(name=name).add(ids,1.,'REPLACE')
bookmark.modifiers.new('Native bookmark chain','ARMATURE').object=rig
report={'book_vertices':len(book_mesh.vertices),'book_width_m':.5,'book_scale':scale,'book_center_idle_m':list(book_center),
 'bookmark_bones':order,'bookmark_rest_points_m':[list(p) for p in rest_points],
 'bookmark_idle_points_m':[list(p) for p in points],'bookmark_width_m':.046,'bookmark_thickness_m':.004,
 'book_rigid_bone':order[-1],'held_orbs':orb_records,'hero_bones':len(rig.data.bones),
 'hand_L_idle_delta':[list(r) for r in hand_delta],'helper_attached_stays_hidden':True}
(ROOT/'config/v18_book_authoring.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_book_drag_v18.blend'))
# Preserve the closed-mouth native basis and the established export convention.
body=bpy.data.objects['Invoker_Body'];keys=body.data.shape_keys.key_blocks;body.data.shape_keys.animation_data_clear()
for key in keys:key.value=0
closed=keys.get('neutral_closed')
if closed:
 basis=keys[0];original=[p.co.copy() for p in basis.data];delta=[p.co-b for p,b in zip(closed.data,original)]
 for key in list(keys)[1:]:
  if key!=closed:
   for p,d in zip(key.data,delta):p.co+=d
 for p,d in zip(basis.data,delta):p.co+=d
 for p,b in zip(closed.data,original):p.co=b
 closed.name='neutral_open'
sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'));import io_scene_valvesource2 as exporter
exporter.register();scene.vs.export_path=str(Path(plan['content'])/Path(plan['hero_dmx']).parent)
scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc';scene.vs.model_scale=39.37007874015748
scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False;scene.vs.material_path='models/invoker_rem';rig.data.vs.implicit_zero_bone=False
rotation=Matrix.Rotation(math.pi/2,4,'Z');rig.matrix_world=rotation@rig.matrix_world
export=bpy.data.collections.new('invoker_rem_body');scene.collection.children.link(export);export.objects.link(rig)
for o in collection.objects:
 if o.type!='MESH':continue
 o.matrix_world=rotation@o.matrix_world;o.hide_set(False);o.hide_viewport=False;export.objects.link(o)
 for slot in o.material_slots:
  if slot.material:
   name=re.sub(r'\.\d{3}$','',slot.material.name);slot.material=bpy.data.materials.get(name) or slot.material;slot.material.name=name
rig.hide_set(False);rig.hide_viewport=False;bpy.context.view_layer.objects.active=rig
assert bpy.ops.export_scene.smd(collection=export.name)=={'FINISHED'}
print('BOOK/HAND ORBS EXPORTED',json.dumps(report),flush=True)
