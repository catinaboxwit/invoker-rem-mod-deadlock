"""Compiled strap/book layout review; no native cloth simulation."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector,Matrix
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
code=(ROOT/'scripts/review_garments_neck_v21.py').read_text().split('samples=[]')[0].replace('v21_garments_neck.gltf','v22_sleeves_straps.gltf').replace('v21_garments_neck_review.gltf','v22_sleeves_straps_review.gltf')
exec(code,globals());rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);bpy.context.view_layer.update();constrain()
book=next(o for o in meshes if any(s.material and s.material.name.startswith('case_straps22') for s in o.material_slots))
graph=bpy.context.evaluated_depsgraph_get();e=book.evaluated_get(graph);m=e.to_mesh();body=[];buckles=[]
for face in m.polygons:
 name=book.material_slots[face.material_index].material.name
 target=body if name.startswith('invoker_kid_book') else buckles if name.startswith('case_buckles22') else None
 if target is not None:target.extend(e.matrix_world@m.vertices[i].co for i in face.vertices)
points=np.array([list(p) for p in body]);focus=Vector(points.mean(0));_,_,axes=np.linalg.svd(points-points.mean(0),full_matrices=False);normal=Vector(axes[2]);front=Vector(np.mean([list(p) for p in buckles],axis=0))-focus
if normal.dot(front)<0:normal=-normal
long=Vector(axes[0]);short=Vector(axes[1]);e.to_mesh_clear()
camera=bpy.data.objects.new('ReviewCamera',bpy.data.cameras.new('ReviewCamera'));scene.collection.objects.link(camera);camera.data.type='ORTHO';scene.camera=camera
scene.world.color=(.2,.2,.2)
for name,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),400),('rim',(0,3,3),500)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=focus+Vector(offset);light.rotation_euler=(focus-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.render.resolution_x=1100;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
def render(filename,target,offset,scale):
 camera.location=target+offset;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale;scene.render.filepath=str(ROOT/'assets/rigged/previews'/filename);bpy.ops.render.render(write_still=True)
render('v22_book_straps_front.png',focus,normal*3+long*.35+short*.3,1.20)
render('v22_book_straps_back.png',focus,-normal*3+long*.35+short*.3,1.20)
render('v22_sleeves_book_layout.png',Vector((0,0,.72)),Vector((2.6,-4.2,2.3)),1.95)
print('COMPILED STRAP LAYOUT REVIEW COMPLETE; no cloth solver executed.',flush=True)
