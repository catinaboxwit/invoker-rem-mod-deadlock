"""Fit normal Persona dragon and its native idle/run to an isolated helper rig."""
import bpy,json,math,re,sys
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());scene=bpy.context.scene
scene.render.fps=30;scene.render.fps_base=1
for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
def load(path):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/path));objs=set(bpy.data.objects)-before
 return objs,next(o for o in objs if o.type=='ARMATURE'),max((o for o in objs if o.type=='MESH' and not o.name.startswith('Icosphere')),key=lambda o:len(o.data.vertices))
textured,_,material_mesh=load('assets/invoker_persona/dragon/trainer_dragon.gltf');material=material_mesh.data.materials[0]
for o in textured:bpy.data.objects.remove(o,do_unlink=True)
objects,source,mesh=load('assets/invoker_persona/dragon/animation_reference/dragon.gltf')
assert mesh.data.uv_layers.active is not None
mesh.data.materials.clear();mesh.data.materials.append(material);material.name='invoker_trainer_dragon'
bindings={s.action.name:(s.action,s.action_slot) for t in source.animation_data.nla_tracks for s in t.strips}
source.animation_data_clear();source.data.pose_position='REST';bpy.context.view_layer.update()
points=[mesh.matrix_world@v.co for v in mesh.data.vertices];lo=Vector(tuple(min(p[i] for p in points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
factor=.45/(hi.z-lo.z);offset=Vector((-(lo.x+hi.x)*.5*factor,-(lo.y+hi.y)*.5*factor,-lo.z*factor))
fit=Matrix.Translation(offset)@Matrix.Scale(factor,4)
helper_objects,rig,_=load('assets/rem/helper/helper_npc.gltf');rig.name='Dragon_Helper_Rig';rig.animation_data_clear();rig.data.pose_position='REST'
for o in helper_objects:
 if o!=rig:bpy.data.objects.remove(o,do_unlink=True)
for o in list(bpy.data.objects):
 if o.name.startswith('Icosphere'):bpy.data.objects.remove(o,do_unlink=True)
helper_world=rig.matrix_world.copy();rest_source={b.name:source.matrix_world@b.matrix_local for b in source.data.bones};mapping={b.name:'fs_'+b.name for b in source.data.bones}
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for b in source.data.bones:
 n=rig.data.edit_bones.new(mapping[b.name]);m=helper_world.inverted()@fit@rest_source[b.name]
 rigid=m.to_quaternion().to_matrix().to_4x4();rigid.translation=m.translation;n.matrix=rigid;n.length=max(.003,b.length*factor)
 n.parent=rig.data.edit_bones[mapping[b.parent.name] if b.parent else 'root_motion'];n.use_connect=False
bpy.ops.object.mode_set(mode='OBJECT')
# Bake the whole uniform fit into geometry once. Bone lengths and animations
# get that same uniform scale, preserving original body and tail proportions.
mesh_world=mesh.matrix_world.copy();mesh.parent=None;mesh.data.transform(fit@mesh_world);mesh.matrix_world=Matrix.Identity(4)
for g in mesh.vertex_groups:g.name=mapping[g.name]
for mod in mesh.modifiers:
 if mod.type=='ARMATURE':mod.object=rig
mesh.name='Normal_Forged_Spirit_Helper';rig.data.pose_position='POSE';source.data.pose_position='POSE';scene.render.fps=30;scene.render.fps_base=1
reports=[]
for source_name,target_name in [('forge_spirit_idle','dragon_idle'),('forge_spirit_run','dragon_run')]:
 source.animation_data_clear();source.animation_data_create();source.animation_data.action,source.animation_data.action_slot=bindings[source_name]
 original,slot=bindings[source_name];start,end=map(round,original.frame_range);cache=[];root0=None
 for frame in range(start,end+1):
  scene.frame_set(frame);bpy.context.view_layer.update();root=(source.matrix_world@source.pose.bones['pelvis'].matrix).translation
  if root0 is None:root0=root.copy()
  remove=Matrix.Translation(Vector((root0.x-root.x,root0.y-root.y,0)))
  desired={}
  for b in source.pose.bones:
   m=helper_world.inverted()@fit@remove@source.matrix_world@b.matrix;q=m.to_quaternion();r=q.to_matrix().to_4x4();r.translation=m.translation;desired[mapping[b.name]]=r
  local={}
  for name,m in desired.items():
   bone=rig.data.bones[name];parent=bone.parent
   local[name]=bone.convert_local_to_pose(m,bone.matrix_local,parent_matrix=desired.get(parent.name,parent.matrix_local),parent_matrix_local=parent.matrix_local,invert=True).decompose()
  cache.append(local)
 action=bpy.data.actions.new(target_name);action.use_fake_user=True;rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=action;previous={}
 for i,row in enumerate(cache):
  for name,(l,q,s) in row.items():
   p=rig.pose.bones[name];p.rotation_mode='QUATERNION';q=q.copy()
   if name in previous and previous[name].dot(q)<0:q.negate()
   previous[name]=q.copy();p.location=l;p.rotation_quaternion=q;p.scale=(1,1,1)
   for attr in ('location','rotation_quaternion'):p.keyframe_insert(attr,frame=i,group=name)
 for c in action.layers[0].strips[0].channelbag(action.slots[0]).fcurves:
  for k in c.keyframe_points:k.interpolation='LINEAR'
 span={n:max(math.degrees(cache[0][mapping[n]][1].rotation_difference(row[mapping[n]][1]).angle) for row in cache) for n in ('tail_2','wing_0_L','leg_lower_L','jaw_0')}
 reports.append({'source':source_name,'action':target_name,'frames':len(cache),'fps':30,'duration':(len(cache)-1)/30,'rotation_span_degrees':span})
source.animation_data_clear();source.hide_viewport=True;source.hide_render=True
rig.animation_data_clear();rig.data.pose_position='REST'
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
for o in scene.objects:
 if o.type=='MESH':o.hide_render=o!=mesh
scene.frame_set(0);bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/dragon_helper_v18.blend'))
report={'source_bones':len(mapping),'helper_bones':len(rig.data.bones),'mapping':mapping,'uniform_scale':factor,
 'normal_tail_unchanged_proportions':True,'height_m':.45,'mesh_vertices':len(mesh.data.vertices),'clips':reports,'root_planar_motion_removed':True}
(ROOT/'config/v18_dragon_helper.json').write_text(json.dumps(report,indent=2))
sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'));import io_scene_valvesource2 as exporter
from io_scene_valvesource2 import utils
exporter.register();scene.vs.export_path=str(Path(plan['content'])/Path(plan['helper_dmx']).parent)
scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc';scene.vs.model_scale=39.37007874015748
scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False;scene.vs.export_keyframe_scale=False;scene.vs.material_path='models/invoker_rem'
rig.data.vs.implicit_zero_bone=False;rotation=Matrix.Rotation(math.pi/2,4,'Z');rig.matrix_world=rotation@rig.matrix_world;mesh.matrix_world=rotation@mesh.matrix_world
collection=bpy.data.collections.new('dragon_helper');scene.collection.children.link(collection);collection.objects.link(rig);collection.objects.link(mesh)
rig.hide_set(False);rig.hide_viewport=False;bpy.context.view_layer.objects.active=rig
assert bpy.ops.export_scene.smd(collection=collection.name)=={'FINISHED'}
for row in reports:
 scene=bpy.context.scene;rig=bpy.data.objects['Dragon_Helper_Rig'];rig.data.pose_position='POSE';rig.animation_data_create();action=bpy.data.actions[row['action']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
 scene.frame_start=0;scene.frame_end=row['frames']-1;scene.frame_set(0)
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;utils.State.update_scene(scene);utils.make_export_list(scene)
 assert bpy.ops.export_scene.smd()=={'FINISHED'}
print('NORMAL DRAGON HELPER EXPORTED',json.dumps(report),flush=True)
