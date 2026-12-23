import bpy
from pathlib import Path
from mathutils import Vector
root=Path('C:/dev/invoker-rem-mod');scene=bpy.context.scene
for o in scene.objects:
 if o.type=='MESH':o.hide_render=True
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(root/'assets/compiled_review/helper_npc_orbs.gltf'))
objects=set(bpy.data.objects)-before;points=[]
bpy.context.view_layer.update()
for obj in objects:
 if obj.type!='MESH':continue
 evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
 points.extend(evaluated.matrix_world@mesh.vertices[i].co for i in {i for p in mesh.polygons for i in p.vertices})
 evaluated.to_mesh_clear()
lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)]);center=(lo+hi)/2
camera=scene.camera;camera.data.type='ORTHO';camera.data.ortho_scale=max(hi-lo)*1.5;camera.location=center+Vector((1,-3,1.5));camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=900;scene.render.resolution_y=650;scene.cycles.samples=24;scene.render.filepath=str(root/'assets/rigged/previews/v6_lil_helper_orbs.png');bpy.ops.render.render(write_still=True)
