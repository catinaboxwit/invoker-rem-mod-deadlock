"""Review compiled poses only; no runtime graph or native cloth simulation."""
import bpy,runpy
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
state=runpy.run_path(str(ROOT/'scripts/audit_persona_shot_v16.py'))
scene=bpy.context.scene;rig=state['rig']
for o in scene.objects:
 if o.type=='MESH':o.hide_viewport=False;o.hide_render=False
scene.render.engine='CYCLES';scene.cycles.samples=16
scene.render.resolution_x=700;scene.render.resolution_y=700;scene.render.resolution_percentage=100
scene.world.color=(.18,.18,.18)
state['pose'](state['compose'](state['bases']['weapon_stand_idle'][0],state['candidate'][0]))
bpy.context.view_layer.update()
graph=bpy.context.evaluated_depsgraph_get();points=[]
for o in scene.objects:
 if o.type!='MESH':continue
 e=o.evaluated_get(graph);m=e.to_mesh();points.extend(e.matrix_world@v.co for v in m.vertices);e.to_mesh_clear()
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in points) for i in range(3)));center=(lo+hi)/2
camera=bpy.data.objects.new('shot_review_camera',bpy.data.cameras.new('shot_review_camera'));scene.collection.objects.link(camera)
camera.location=center+Vector((2.5,-4,1.7));camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO';camera.data.ortho_scale=max(hi-lo)*1.3;scene.camera=camera
print('REVIEW BOUNDS',lo[:],hi[:],flush=True)
for name,offset,power,size in [('key',(2,-3,4),450,4),('fill',(-3,-1,2),280,3),('rim',(0,3,3),500,3)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light)
 light.location=center+Vector(offset);light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.shape='DISK';light.data.size=size
for i in (0,7):
 state['pose'](state['compose'](state['bases']['weapon_stand_idle'][i],state['candidate'][i]))
 scene.render.filepath=str(ROOT/f'assets/rigged/previews/v16_compiled_shot_{i:02}.png');bpy.ops.render.render(write_still=True)
print('COMPILED POSE REVIEW COMPLETE. No game graph or physics executed.')
