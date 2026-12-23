"""Export each original Persona orb rig with its native idle, centered and fitted."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];plan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());CONTENT=Path(plan['content'])
sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'));import io_scene_valvesource2 as exporter
from io_scene_valvesource2 import utils
exporter.register();reports=[]
for name in ('quas','wex','exort'):
 for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
 bpy.ops.import_scene.gltf(filepath=str(ROOT/f'assets/invoker_persona/orbs/{name}/{name}.gltf'))
 rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)]
 bindings={s.action.name:(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips};action,slot=bindings[f'invoker_{name}_idle'];rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=slot
 for curve in list(action.layers[0].strips[0].channelbag(slot).fcurves):
  if not curve.data_path.startswith('pose.bones['):action.layers[0].strips[0].channelbag(slot).fcurves.remove(curve)
 root=next(b for b in rig.pose.bones if b.parent is None);bag=action.layers[0].strips[0].channelbag(slot)
 for curve in list(bag.fcurves):
  if curve.data_path==f'pose.bones["{root.name}"].location':bag.fcurves.remove(curve)
 root.location=(0,0,0);scene=bpy.context.scene;scene.render.fps=30;start,end=map(round,action.frame_range);points=[]
 for f in range(start,end+1):
  scene.frame_set(f);bpy.context.view_layer.update();graph=bpy.context.evaluated_depsgraph_get()
  for obj in meshes:
   ev=obj.evaluated_get(graph);m=ev.to_mesh();points.extend(ev.matrix_world@v.co for v in m.vertices);ev.to_mesh_clear()
 lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)]);center=(lo+hi)/2;factor=(2.30*.0254)/max(hi-lo);radius=max((p-center).length*factor for p in points)
 fit=Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Scale(factor,4)@Matrix.Translation(-center)
 original=[(o,o.matrix_world.copy()) for o in [rig]+meshes]
 for o,w in original:o.matrix_world=fit@w
 for obj in meshes:
  for mat in obj.data.materials:mat.name='invoker_sprite_'+name
 collection=bpy.data.collections.new('orb_'+name);scene.collection.children.link(collection)
 for o in [rig]+meshes:collection.objects.link(o)
 scene.vs.export_path=str(CONTENT/'models/invoker_rem/hand22');scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc';scene.vs.model_scale=39.37007874015748;scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False;scene.vs.export_keyframe_scale=False;scene.vs.material_path='models/invoker_rem';rig.data.vs.implicit_zero_bone=False
 rig_name=rig.name;action_name=action.name
 rig.animation_data_clear();rig.data.pose_position='REST';bpy.context.view_layer.objects.active=rig
 assert bpy.ops.export_scene.smd(collection=collection.name)=={'FINISHED'}
 rig=bpy.data.objects[rig_name];action=bpy.data.actions[action_name];slot=action.slots[0];scene=bpy.context.scene
 rig.data.pose_position='POSE';rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=slot;scene.frame_start=start;scene.frame_end=end
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;utils.State.update_scene(scene);utils.make_export_list(scene)
 assert bpy.ops.export_scene.smd()=={'FINISHED'}
 reports.append({'name':name,'idle':action_name,'start':start,'end':end,'fps':30,'scale':factor,'bounding_radius_m_all_frames':radius,'root_translation_removed':True})
(ROOT/'config/v22_animated_orbs.json').write_text(json.dumps(reports,indent=2));print('EXPORTED ORIGINAL ORB IDLES',reports,flush=True)
