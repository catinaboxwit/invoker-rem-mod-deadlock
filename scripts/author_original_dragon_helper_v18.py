"""Use the original dragon rig/skin/actions directly, with helper attachment roots."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());scene=bpy.context.scene;scene.render.fps=30;scene.render.fps_base=1
for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
def load(path):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/path));objects=set(bpy.data.objects)-before
 return objects,next(o for o in objects if o.type=='ARMATURE'),max((o for o in objects if o.type=='MESH' and not o.name.startswith('Icosphere')),key=lambda o:len(o.data.vertices))
textured,_,matmesh=load('assets/invoker_persona/dragon/trainer_dragon.gltf');material=matmesh.data.materials[0]
for o in textured:bpy.data.objects.remove(o,do_unlink=True)
objects,rig,mesh=load('assets/invoker_persona/dragon/animation_reference/dragon.gltf');rig.name='Dragon_Helper_Rig';mesh.name='Normal_Forged_Spirit_Helper'
bindings={s.action.name:(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips}
source_names=[b.name for b in rig.data.bones];mesh.data.materials.clear();mesh.data.materials.append(material);material.name='invoker_trainer_dragon'
rig.animation_data_clear();rig.data.pose_position='REST';bpy.context.view_layer.update()
points=[mesh.matrix_world@v.co for v in mesh.data.vertices];lo=Vector(tuple(min(p[i] for p in points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
factor=.45/(hi.z-lo.z);offset=Vector((-(lo.x+hi.x)*.5*factor,-(lo.y+hi.y)*.5*factor,-lo.z*factor));fit=Matrix.Translation(offset)@Matrix.Scale(factor,4)
original_world=rig.matrix_world.copy();mesh_world=mesh.matrix_world.copy();pelvis_matrix=rig.data.bones['pelvis'].matrix_local.copy()
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
root=rig.data.edit_bones.new('root_motion');root.head=(0,0,0);root.tail=(0,.1,0)
# AG2's Maya-axis root convention: the original Rem helper uses this same
# X+90 bind frame, yielding identity at the sampling skeleton's root.
root.matrix=Matrix.Rotation(math.pi/2,4,'X')
pelvis=rig.data.edit_bones['pelvis'];pelvis.parent=root;pelvis.use_connect=False;pelvis.matrix=pelvis_matrix
cog=rig.data.edit_bones.new('cog');cog.head=pelvis.head;cog.tail=cog.head+Vector((0,.1,0));cog.parent=root;cog.use_connect=False
bpy.ops.object.mode_set(mode='OBJECT')
assert max(abs(rig.data.bones['pelvis'].matrix_local[i][j]-pelvis_matrix[i][j]) for i in range(4) for j in range(4))<1e-5
rig.matrix_world=fit@original_world;mesh.matrix_world=fit@mesh_world
reports=[]
for source_name,target_name in [('forge_spirit_idle','dragon_idle'),('forge_spirit_run','dragon_run')]:
 source_action,slot=bindings[source_name];source_action.use_fake_user=True;action=source_action.copy();action.name=target_name;action.use_fake_user=True
 bag=action.layers[0].strips[0].channelbag(action.slots[0])
 for curve in list(bag.fcurves):
  if not curve.data_path.startswith('pose.bones['):bag.fcurves.remove(curve)
 start,end=map(round,action.frame_range);assert start==0
 reports.append({'source':source_name,'action':target_name,'frames':end+1,'fps':30,'duration':end/30})
rig.animation_data_clear();rig.data.pose_position='REST'
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
for o in list(scene.objects):
 if o.type=='MESH' and o!=mesh:bpy.data.objects.remove(o,do_unlink=True)
scene.frame_set(0);bpy.context.view_layer.update()
report={'source_bones':47,'helper_bones':len(rig.data.bones),'mapping':{n:n for n in source_names},'uniform_scale':factor,
 'fit_offset_m':list(offset),'source_rig_world':[list(row) for row in original_world],
 'normal_tail_unchanged_proportions':True,'original_skin_and_bind_frames_preserved':True,'height_m':.45,
 'mesh_vertices':len(mesh.data.vertices),'clips':reports,'object_transform_tracks_removed':True}
(ROOT/'config/v18_dragon_helper.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/dragon_helper_v18.blend'))
sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'));import io_scene_valvesource2 as exporter
from io_scene_valvesource2 import utils
exporter.register();scene.vs.export_path=str(Path(plan['content'])/Path(plan['helper_dmx']).parent)
scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc';scene.vs.model_scale=39.37007874015748
scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False;scene.vs.export_keyframe_scale=False;scene.vs.material_path='models/invoker_rem';rig.data.vs.implicit_zero_bone=False
rotation=Matrix.Rotation(math.pi/2,4,'Z');rig.matrix_world=rotation@rig.matrix_world;mesh.matrix_world=rotation@mesh.matrix_world
collection=bpy.data.collections.new('dragon_helper');scene.collection.children.link(collection);collection.objects.link(rig);collection.objects.link(mesh);bpy.context.view_layer.objects.active=rig
assert bpy.ops.export_scene.smd(collection=collection.name)=={'FINISHED'}
for row in reports:
 scene=bpy.context.scene;rig=bpy.data.objects['Dragon_Helper_Rig'];rig.data.pose_position='POSE';rig.animation_data_create();action=bpy.data.actions[row['action']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
 scene.frame_start=0;scene.frame_end=row['frames']-1;scene.frame_set(0);bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
 utils.State.update_scene(scene);utils.make_export_list(scene);assert bpy.ops.export_scene.smd()=={'FINISHED'}
print('ORIGINAL DRAGON RIG EXPORTED',json.dumps(report),flush=True)
