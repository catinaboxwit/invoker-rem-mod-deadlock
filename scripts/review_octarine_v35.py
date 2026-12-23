"""Check the compiled Core, export portable assets and illustrate entity scaling."""
import bpy,bmesh,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];outdir=ROOT/'assets/extracted_items/octarine_core';outdir.mkdir(parents=True,exist_ok=True)
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/v35_reference/hermit_crab_octarine.gltf'))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.name.startswith('Icosphere')]
for arm in [o for o in bpy.context.scene.objects if o.type=='ARMATURE']:arm.animation_data_clear();arm.data.pose_position='REST'
for o in objects:
 bm=bmesh.new();bm.from_mesh(o.data);keep={i for i,m in enumerate(o.data.materials) if m and m.name=='hermit_crab_octarine'};bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index not in keep],context='FACES');bm.to_mesh(o.data);bm.free()
 for mod in list(o.modifiers):o.modifiers.remove(mod)
 world=o.matrix_world.copy();o.parent=None;o.matrix_world=world;o.vertex_groups.clear()
bpy.ops.object.select_all(action='DESELECT')
for o in objects:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(outdir/'octarine_core_dota.glb'),export_format='GLB',use_selection=True,export_animations=False)
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/compiled_review/v35_octarine_core.gltf'));scene=bpy.context.scene;objects=[o for o in scene.objects if o.type=='MESH' and not o.name.startswith('Icosphere')];assert len(objects)==1;obj=objects[0];p=np.array([list(obj.matrix_world@v.co) for v in obj.data.vertices]);assert np.isfinite(p).all();assert len(obj.data.polygons)==4464;bounds=[p.min(0).tolist(),p.max(0).tolist()];radius=float(np.linalg.norm(p,axis=1).max());assert radius<7*.0254;assert abs(float(np.max(np.ptp(p,axis=0)))-12.678963661193848*.0254)<.00001
bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.ops.export_scene.gltf(filepath=str(outdir/'octarine_core_deadlock.glb'),export_format='GLB',use_selection=True,export_animations=False)
fit=json.loads((ROOT/'config/v35_octarine_fit.json').read_text());steps=[];original=obj.matrix_world.copy();previous=None
for scale in (.25,.5,1.,1.5,2.):
 obj.matrix_world=original@Matrix.Scale(scale,4);bpy.context.view_layer.update();points=np.array([list(obj.matrix_world@v.co) for v in obj.data.vertices]);extent=float(np.ptp(points,axis=0).max());assert abs(extent-float(np.ptp(p,axis=0).max())*scale)<1e-6;assert previous is None or extent>previous;previous=extent;steps.append({'illustrative_entity_scale':scale,'maximum_extent_m':extent})
obj.matrix_world=original
report={'passed':True,'vertices':len(obj.data.vertices),'triangles':len(obj.data.polygons),'bounds_m':bounds,'maximum_radius_m':radius,'native_collision_radius_m':7*.0254,'mesh_fits_preserved_native_collision_sphere':True,'uniform_growth_samples':steps,'growth_evaluation':'Illustrative model transforms only; native soul-count variables and live game entity not executed. Existing entity/gameplay files are unchanged.','actual_dota_courier_component':True,'live_game_tested':False};(ROOT/'reports/v35_pose_review.json').write_text(json.dumps(report,indent=2));print('COMPILED CORE/FIT/GROWTH CHECKS PASSED',report['triangles'],'triangles;',radius,'m radius',flush=True)
cam=bpy.data.objects.new('Core35',bpy.data.cameras.new('Core35'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),250),('fill',(-3,-1,2),180),('rim',(0,3,3),220)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=Vector(offset)*.5;light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=2
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=850;scene.render.resolution_y=850;scene.render.resolution_percentage=100
for label,offset in [('front',(2,-4,2.2)),('back',(-2,4,2.2))]:
 cam.location=Vector(offset)*.4;cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.43;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v35_compiled_octarine_{label}.png');bpy.ops.render.render(write_still=True)
