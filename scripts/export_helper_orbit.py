"""Export centered orb models and review the particle orbit (Blender, v5 scene)."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools/BlenderSource2Tools'))
import io_scene_valvesource2 as exporter
exporter.register()
scene = bpy.context.scene
scene.frame_set(0)
bpy.data.objects['Rem_Rig'].data.pose_position = 'REST'
bpy.context.view_layer.update()
scale = json.loads((ROOT/'reports/helper_npc_fit.json').read_text())['uniform_scale']
sources = []
for name in ('Quas', 'Wex', 'Exort'):
    obj = bpy.data.objects['Runtime_Orb_'+name]
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    vertices = [ev.matrix_world@v.co for v in mesh.vertices]
    lo = Vector([min(p[i] for p in vertices) for i in range(3)])
    hi = Vector([max(p[i] for p in vertices) for i in range(3)])
    center = (lo+hi)/2
    vertices = [(p-center)*scale for p in vertices]
    sources.append((name, vertices, [list(p.vertices) for p in mesh.polygons],
                    [list(x.uv) for x in mesh.uv_layers.active.data], obj.data.materials[0].name))
    ev.to_mesh_clear()
radii = [max(v.length for v in row[1]) for row in sources]
# The bounding spheres remain separated at every phase, including different orbs' sizes.
radius = max(.135, (sum(sorted(radii)[-2:])+.025)/math.sqrt(3))
period = 5.0
scene.vs.export_path = str(ROOT/'staging/orbit_sources/models/invoker_rem/orbit')
scene.vs.export_format = 'DMX'
scene.vs.dmx_encoding = '9'
scene.vs.dmx_format = '22_modeldoc'
scene.vs.model_scale = 39.37007874015748
scene.vs.up_axis = 'Z'
scene.vs.bone_swap_forward_axis = False
scene.vs.material_path = 'models/invoker_rem'
review = []
for name, vertices, polygons, uvs, material in sources:
    scene = bpy.context.scene
    collection = bpy.data.collections.new('orb_'+name.lower())
    scene.collection.children.link(collection)
    arm = bpy.data.armatures.new('OrbRoot_'+name)
    rig = bpy.data.objects.new('OrbRoot_'+name, arm)
    collection.objects.link(rig)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    bone = arm.edit_bones.new('root'); bone.head = (0,0,0); bone.tail = (0,0,.01)
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.vs.implicit_zero_bone = False
    mesh = bpy.data.meshes.new('Orbit_'+name)
    mesh.from_pydata(vertices, [], polygons); mesh.update()
    uv = mesh.uv_layers.new(name='UVMap')
    for a,b in zip(uv.data,uvs): a.uv = b
    mesh.materials.append(bpy.data.materials[material])
    for p in mesh.polygons: p.use_smooth = True
    obj = bpy.data.objects.new('Orbit_'+name, mesh); collection.objects.link(obj)
    group = obj.vertex_groups.new(name='root'); group.add(list(range(len(vertices))),1.,'REPLACE')
    obj.modifiers.new('Root', 'ARMATURE').object = rig
    rotation = Matrix.Rotation(math.pi/2,4,'Z')
    obj.matrix_world = rotation; rig.matrix_world = rotation
    status = bpy.ops.export_scene.smd(collection=collection.name)
    assert status == {'FINISHED'}
    # The exporter undoes its temporary state: reacquire objects by name.
    obj = bpy.data.objects['Orbit_'+name]; rig = bpy.data.objects['OrbRoot_'+name]
    obj.modifiers.clear(); obj.vertex_groups.clear(); obj.matrix_world = Matrix.Identity(4)
    review.append(obj.name)
    rig.hide_render = True

scene = bpy.context.scene
for obj in scene.objects:
    if obj.type=='MESH': obj.hide_render = obj.name not in review
scene.render.fps = 30
scene.frame_start = 0; scene.frame_end = 150
for i,name in enumerate(review):
    obj = bpy.data.objects[name]
    for frame in range(151):
        theta = 2*math.pi*(frame/150+i/3)
        obj.location = (radius*math.cos(theta),radius*math.sin(theta),.3)
        obj.keyframe_insert(data_path='location',frame=frame)
    for fc in obj.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for key in fc.keyframe_points: key.interpolation = 'LINEAR'
scene.frame_set(0)
center = Vector((0,0,.3)); camera = scene.camera
camera.data.type = 'ORTHO'; camera.data.ortho_scale = (radius+max(radii))*3.0
camera.location = center+Vector((.65,-1,1.1))
camera.rotation_euler = (center-camera.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x = 480; scene.render.resolution_y = 480
scene.cycles.samples = 12
scene.render.image_settings.file_format = 'PNG'
out = ROOT/'assets/rigged/previews/orbit'; out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/helper_orbit_review.blend'))
for frame in range(0,150,10):
    scene.frame_set(frame)
    scene.render.filepath = str(out/f'{frame:03}.png')
    bpy.ops.render.render(write_still=True)
report = {'radius_m':radius,'period_seconds':period,'angular_speed_degrees':360/period,
          'orb_bounding_radii_m':dict(zip(('quas','wex','exort'),radii)),
          'phase_degrees':[0,120,240], 'minimum_surface_gap_m':math.sqrt(3)*radius-sum(sorted(radii)[-2:]),
          'coordinate_system':'Z up; world-horizontal circle centered at helper ability_apply',
          'preview_is_particle_math_reconstruction':True}
(ROOT/'reports/helper_orbit_geometry.json').write_text(json.dumps(report,indent=2))
print('ORBIT GEOMETRY',json.dumps(report),flush=True)
