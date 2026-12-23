"""Render the actual Octarine courier mesh to identify a usable item component."""
import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/v35_reference/hermit_crab_octarine.gltf'))
scene=bpy.context.scene;meshes=[o for o in scene.objects if o.type=='MESH' and not o.name.startswith('Icosphere')]
for arm in [o for o in scene.objects if o.type=='ARMATURE']:
 arm.animation_data_clear();arm.data.pose_position='REST'
for o in meshes:
 bm=bmesh.new();bm.from_mesh(o.data);keep={i for i,m in enumerate(o.data.materials) if m and m.name=='hermit_crab_octarine'};bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index not in keep],context='FACES');bm.to_mesh(o.data);bm.free()
points=[o.matrix_world@v.co for o in meshes for v in o.data.vertices];lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)]);focus=(lo+hi)/2;extent=max(hi-lo);rows=[]
for o in meshes:
 rows.append({'object':o.name,'vertices':len(o.data.vertices),'materials':[s.material.name if s.material else None for s in o.material_slots],'bounds_min':list(lo),'bounds_max':list(hi)})
(ROOT/'reports/v35_octarine_courier_geometry.json').write_text(json.dumps(rows,indent=2))
cam=bpy.data.objects.new('InspectOctarine',bpy.data.cameras.new('InspectOctarine'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=extent*1.5;scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),400),('fill',(-3,-1,2),350),('rim',(0,3,3),400)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=focus+Vector(offset)*extent;light.rotation_euler=(focus-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=extent*3
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=800;scene.render.resolution_y=800;scene.render.resolution_percentage=100
for label,offset in [('front',(2,-4,2.8)),('back',(-2,4,2.8))]:
 cam.location=focus+Vector(offset)*extent;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(ROOT/f'assets/rigged/previews/v35_octarine_core_{label}.png');bpy.ops.render.render(write_still=True)
