"""Export the same closed tome for Rem's detached/thrown pillow prop."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());book=json.loads((ROOT/'config/v18_book_authoring.json').read_text());scene=bpy.context.scene
hero=bpy.data.objects['Rem_Rig'];hero.animation_data_clear();hero.data.pose_position='REST'
for p in hero.pose.bones:p.matrix_basis=Matrix.Identity(4)
body=Matrix(book['reference_body_bind_world']);center=(Vector(book['case_body_local_bounds_m'][0])+Vector(book['case_body_local_bounds_m'][1]))/2
rotation=Matrix.Rotation(math.pi/2,4,'X');transform=rotation@Matrix.Translation(-center)@body.inverted()
collection=bpy.data.collections.new('closed_book_loose');scene.collection.children.link(collection)
arm=bpy.data.armatures.new('ClosedBookRoot');rig=bpy.data.objects.new('ClosedBookRoot',arm);collection.objects.link(rig)
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT');b=arm.edit_bones.new('root');b.matrix=rotation;b.length=.01;bpy.ops.object.mode_set(mode='OBJECT')
for name in ('Dragged_Persona_Book','Closed_Book_Page_Block','Large_Bookmark_Grip'):
 source=bpy.data.objects[name];o=source.copy();o.data=source.data.copy();o.name='Loose_'+name;o.parent=None;o.data.transform(transform@source.matrix_world);o.matrix_world=Matrix.Identity(4);o.modifiers.clear();o.vertex_groups.clear();o.vertex_groups.new(name='root').add(list(range(len(o.data.vertices))),1.,'REPLACE');o.modifiers.new('Rigid loose book','ARMATURE').object=rig;collection.objects.link(o)
sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'));import io_scene_valvesource2 as exporter
exporter.register();scene.vs.export_path=str(Path(plan['content'])/Path(plan['loose_book_dmx']).parent)
scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc';scene.vs.model_scale=39.37007874015748;scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False;scene.vs.material_path='models/invoker_rem';arm.vs.implicit_zero_bone=False
native=Matrix.Rotation(math.pi/2,4,'Z');rig.matrix_world=native
for o in collection.objects:
 if o.type=='MESH':o.matrix_world=native@o.matrix_world;o.hide_set(False);o.hide_viewport=False
bpy.context.view_layer.objects.active=rig;assert bpy.ops.export_scene.smd(collection=collection.name)=={'FINISHED'}
print('DETACHED CLOSED BOOK EXPORTED')
