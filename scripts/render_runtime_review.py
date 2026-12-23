"""Review compiled geometry with authored idle + orb poses; not an engine test."""
from pathlib import Path
import bpy
import sys
ROOT=Path(__file__).resolve().parents[1]
scene=bpy.context.scene
for obj in scene.objects:
    if obj.type=='MESH':obj.hide_render=True
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/compiled_review/runtime_compiled.gltf'))
objects=set(bpy.data.objects)-before
rig=next(o for o in objects if o.type=='ARMATURE')
rig.animation_data_clear()
rig.animation_data_create()
idle=bpy.data.actions['Invoker_Idle_Claw_Orbs']
orb=bpy.data.actions['Invoker_Runtime_Orb_Loop']
import json
orb_bones=[name for mapping in json.loads((ROOT/'config/runtime_orbs.json').read_text())['mapping'].values() for name in mapping.values()]
combined=idle.copy()
bag=combined.layers[0].strips[0].channelbag(combined.slots[0])
orb_bag=orb.layers[0].strips[0].channelbag(orb.slots[0])
for curve in list(bag.fcurves):
    if any(curve.data_path.startswith('pose.bones["'+name+'"]') for name in orb_bones):bag.fcurves.remove(curve)
for curve in orb_bag.fcurves:
    target=bag.fcurves.new(curve.data_path,index=curve.array_index)
    for point in curve.keyframe_points:
        key=target.keyframe_points.insert(point.co.x,point.co.y)
        key.interpolation=point.interpolation
rig.animation_data.action=combined
rig.animation_data.action_slot=combined.slots[0]
scene.frame_set(0)
root=rig.pose.bones['balloon_attach']
root.rotation_mode='QUATERNION'
root.matrix=rig.pose.bones['hand_R'].matrix.copy()
for attribute in ('location','rotation_quaternion','scale'):root.keyframe_insert(attribute,frame=0)
scene.frame_set(0)
bpy.context.view_layer.update()
source=bpy.data.objects['Rem_Rig']
source.animation_data_clear()
source.animation_data_create()
source.animation_data.action=combined
source.animation_data.action_slot=combined.slots[0]
scene.frame_set(0)
bpy.context.view_layer.update()
graph=bpy.context.evaluated_depsgraph_get()
def bounds(obj,material=None):
    evaluated=obj.evaluated_get(graph)
    mesh=evaluated.to_mesh()
    ids={i for polygon in mesh.polygons if material is None or polygon.material_index==material for i in polygon.vertices}
    points=[evaluated.matrix_world@mesh.vertices[i].co for i in ids]
    result=[min(v[a] for v in points) for a in range(3)]+[max(v[a] for v in points) for a in range(3)]
    evaluated.to_mesh_clear()
    return result
compiled=max((o for o in objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
errors={}
hero_orbs=any('sprite_quas' in s.name for s in compiled.material_slots)
for orb_name in (('Quas','Wex','Exort') if hero_orbs else ()):
    index=next(i for i,s in enumerate(compiled.material_slots) if 'sprite_'+orb_name.lower() in s.name)
    a=bounds(compiled,index)
    b=bounds(bpy.data.objects['Runtime_Orb_'+orb_name])
    errors[orb_name]=max(abs(x-y) for x,y in zip(a,b))
    assert errors[orb_name]<.001,(orb_name,errors[orb_name])
(ROOT/'reports/runtime_compiled_orb_review.json').write_text(json.dumps({'authored_idle_bounds_error_m':errors,'engine_test':False},indent=2))
dragon_slot=next(i for i,s in enumerate(compiled.material_slots) if 'invoker_trainer_dragon' in s.name)
dragon_error=max(abs(a-b) for a,b in zip(bounds(compiled,dragon_slot),bounds(bpy.data.objects['Forged_Dragon_Pillow'])))
assert dragon_error<.001,('Compiled dragon bind/pose mismatch',dragon_error)
(ROOT/'reports/runtime_compiled_dragon_review.json').write_text(json.dumps({'idle_bounds_error_m':dragon_error,'engine_test':False},indent=2))
scene.render.resolution_x=1000
scene.render.resolution_y=1000
scene.cycles.samples=32
scene.render.filepath=str(ROOT/'assets/rigged/previews/runtime_compiled_review.png')
if '--no-render' not in sys.argv:bpy.ops.render.render(write_still=True)
print('COMPILED RUNTIME REVIEW: authored pose and follow emulation, not engine execution.')
