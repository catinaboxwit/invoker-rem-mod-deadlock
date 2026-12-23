"""Extract one real Persona page, retaining its two-joint skin and UVs."""
import bpy,json,math,sys,collections
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));from v23_native import dm,hierarchy,worlds
p=json.loads((ROOT/'config/runtime_v39_plan.json').read_text());content=Path(p['content']);doc=dm.load(str(ROOT/'assets/v24_reference/dota/models/heroes/invoker_kid/invoker_kid_book_invoker_kid_book_model.dmx'));source=next(e for e in doc.elements if e.type=='DmeMesh');model=next(e for e in doc.elements if e.type=='DmeModel');v=source['currentState'];jointnames=[j.name for j in model['jointList']];influences=v['jointCount'];selected=[];polygon=[];wanted={'page_r_leaf_2','page_r_leaf_2_2'}
for i in source['faceSets'][0]['faces']:
 if i<0:
  owners={jointnames[v['blendindices$0'][j*influences+k]] for j in polygon for k in range(influences) if v['blendweights$0'][j*influences+k]>.001}
  if owners<=wanted:selected.append(polygon)
  polygon=[]
 else:polygon.append(int(i))
ids=sorted({i for face in selected for i in face});positions=np.array([v['position$0'][v['position$0Indices'][i]] for i in ids]);center=(positions.min(0)+positions.max(0))/2;radius=float(np.linalg.norm(positions-center,axis=1).max());factor=.0254/radius;fit=(positions-center)*factor;mapping={n:i for i,n in enumerate(ids)}
for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=0;scene.frame_end=30
mesh=bpy.data.meshes.new('NativePersonaPage');mesh.from_pydata(fit.tolist(),[],[[mapping[i] for i in face] for face in selected]);mesh.update();obj=bpy.data.objects.new('page',mesh);scene.collection.objects.link(obj);uv=mesh.uv_layers.new(name='UVMap')
for face in mesh.polygons:
 for loop in face.loop_indices:
  vi=mesh.loops[loop].vertex_index;native=ids[vi];native_uv=v['texcoord$0'][v['texcoord$0Indices'][native]];uv.data[loop].uv=(native_uv[0],1-native_uv[1])
mat=bpy.data.materials.new('invoker_kid_book');mesh.materials.append(mat)
armdata=bpy.data.armatures.new('PageFlutter');rig=bpy.data.objects.new('PageFlutter',armdata);scene.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT');joints,parents=hierarchy(model);nativeworld=worlds(joints,parents);root=armdata.edit_bones.new('paper_root');root.head=(0,0,0);root.tail=(0,.01,0)
for name in ['page_r_leaf_2','page_r_leaf_2_2']:
 bone=armdata.edit_bones.new(name);bone.length=.01;world=nativeworld[name];m=np.eye(4);m[:3,:3]=world[:3,:3];m[:3,3]=(world[:3,3]-center)*factor;bone.matrix=Matrix(m.tolist());bone.parent=root if name=='page_r_leaf_2' else armdata.edit_bones['page_r_leaf_2']
bpy.ops.object.mode_set(mode='OBJECT');modifier=obj.modifiers.new('OriginalPageSkin','ARMATURE');modifier.object=rig
for name in wanted:
 group=obj.vertex_groups.new(name=name)
 for local,native in enumerate(ids):
  weight=sum(w for j,w in zip(v['blendindices$0'][native*influences:native*influences+influences],v['blendweights$0'][native*influences:native*influences+influences]) if jointnames[j]==name)
  if weight>0:group.add([local],weight,'REPLACE')
for bone in rig.pose.bones:bone.rotation_mode='XYZ'
for frame in range(31):
 t=2*math.pi*frame/30;rig.pose.bones['page_r_leaf_2'].rotation_euler=(math.radians(4)*math.sin(t),0,0);rig.pose.bones['page_r_leaf_2_2'].rotation_euler=(math.radians(13)*math.sin(t+.6)-math.radians(13)*math.sin(.6),math.radians(3)*math.sin(2*t),0)
 for name in wanted:rig.pose.bones[name].keyframe_insert('rotation_euler',frame=frame)
action=rig.animation_data.action;action.name='page_flutter39'
for layer in action.layers:
 for strip in layer.strips:
  for bag in strip.channelbags:
   for curve in bag.fcurves:
    for key in curve.keyframe_points:key.interpolation='LINEAR'
sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'));import io_scene_valvesource2 as exporter;from io_scene_valvesource2 import utils
exporter.register();collection=bpy.data.collections.new('page_mesh');scene.collection.children.link(collection)
for o in (rig,obj):collection.objects.link(o)
out=content/'models/invoker_rem/pages39';out.mkdir(parents=True,exist_ok=True);scene.vs.export_path=str(out);scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc';scene.vs.model_scale=39.37007874015748;scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False;scene.vs.export_keyframe_scale=False;scene.vs.material_path='models/invoker_rem';rig.data.vs.implicit_zero_bone=False
rig_name=rig.name;action_name=action.name;rig.animation_data_clear();rig.data.pose_position='REST';assert bpy.ops.export_scene.smd(collection=collection.name)=={'FINISHED'}
rig=bpy.data.objects[rig_name];action=bpy.data.actions[action_name];scene=bpy.context.scene;rig.data.pose_position='POSE';rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;utils.State.update_scene(scene);utils.make_export_list(scene);assert bpy.ops.export_scene.smd()=={'FINISHED'}
# Retain a compact editable authoring scene and provenance.
scene=bpy.context.scene;scene.frame_set(0);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/v39_loose_page.blend'));(ROOT/'config/v39_page_source.json').write_text(json.dumps({'source_model':'models/heroes/invoker_kid/invoker_kid_book.vmdl','source_joints':sorted(wanted),'source_faces':selected,'source_vertex_indices':ids,'source_center_source':center.tolist(),'source_radius_source':radius,'uniform_fit_to_one_source_unit_radius':1/radius,'source_uvs_and_two_bone_skin_retained':True,'vertices':len(ids),'triangles':len(selected),'flutter_frames':31,'flutter_fps':30,'loop_seconds':1.,'exported_mesh':p['page_mesh'],'exported_animation':p['page_animation']},indent=2));print('PAGE EXPORTED',len(ids),'vertices',len(selected),'faces',flush=True)
