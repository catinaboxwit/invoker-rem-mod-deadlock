"""Export the three orb meshes on each original Lil Helper skeleton."""
import bpy,json,sys,re
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'))
import io_scene_valvesource2 as exporter
exporter.register();variant=sys.argv[sys.argv.index('--')+1]
scene=bpy.context.scene;scene.frame_set(0);hero=bpy.data.objects['Rem_Rig'];hero.data.pose_position='REST';bpy.context.view_layer.update()
sources=[]
for name in ('Quas','Wex','Exort'):
    obj=bpy.data.objects['Runtime_Orb_'+name];evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());data=evaluated.to_mesh()
    sources.append((name,[evaluated.matrix_world@v.co for v in data.vertices],[list(p.vertices) for p in data.polygons],
                    [[list(loop.uv) for loop in data.uv_layers.active.data]],obj.data.materials[0]))
    evaluated.to_mesh_clear()
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/f'assets/rem/helper/helper_{variant}.gltf'))
objects=set(bpy.data.objects)-before;meshes=[o for o in objects if o.type=='MESH']
points=[o.matrix_world@v.co for o in meshes for v in o.data.vertices];lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)])
if variant=='npc':
    # NPC's invisible sphere is a proxy, not the visible helper's footprint.
    reference=json.loads((ROOT/'reports/helper_ui_fit.json').read_text())['original_bounds_m']
    lo,hi=Vector(reference[0]),Vector(reference[1])
rig=next((o for o in objects if o.type=='ARMATURE'),None)
if rig is None:
    data=bpy.data.armatures.new('Helper_UI_Rig');rig=bpy.data.objects.new('Helper_UI_Rig',data);scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bone=data.edit_bones.new('root');bone.head=(0,0,0);bone.tail=(0,0,.01);bpy.ops.object.mode_set(mode='OBJECT')
rig.animation_data_clear();rig.data.pose_position='REST'
all_points=[p for _,vertices,_,_,_ in sources for p in vertices];a=Vector([min(p[i] for p in all_points) for i in range(3)]);b=Vector([max(p[i] for p in all_points) for i in range(3)])
scale=max(hi-lo)*.8/max(b-a);center=(lo+hi)/2;origin=(a+b)/2
parent='cog' if 'cog' in rig.data.bones else rig.data.bones[0].name
collection=bpy.data.collections.new('helper_'+variant+'_orbs');scene.collection.children.link(collection);collection.objects.link(rig)
created=[]
for name,vertices,polygons,uvs,material in sources:
    data=bpy.data.meshes.new('Helper_'+name);data.from_pydata([center+(p-origin)*scale for p in vertices],[],polygons);data.update()
    uv=data.uv_layers.new(name='UVMap')
    for loop,value in zip(uv.data,uvs[0]):loop.uv=value
    obj=bpy.data.objects.new('Helper_'+name,data);collection.objects.link(obj);created.append(obj)
    canonical=re.sub(r'\.\d{3}$','',material.name);existing=bpy.data.materials.get(canonical)
    if existing:material=existing
    else:material.name=canonical
    data.materials.append(material)
    for p in data.polygons:p.use_smooth=True
    group=obj.vertex_groups.new(name=parent);group.add(list(range(len(data.vertices))),1.,'REPLACE')
    mod=obj.modifiers.new('Helper skeleton','ARMATURE');mod.object=rig
for obj in scene.objects:
    if obj.type=='MESH':obj.hide_render=obj not in created
scene.vs.export_path=str(ROOT/'staging/content/models/invoker_rem');scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc'
scene.vs.model_scale=39.37007874015748;scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False;scene.vs.material_path='models/invoker_rem'
rig.data.vs.implicit_zero_bone=False
rotation=Matrix.Rotation(3.141592653589793/2,4,'Z');rig.matrix_world=rotation@rig.matrix_world
for obj in created:obj.matrix_world=rotation@obj.matrix_world
bpy.ops.object.select_all(action='DESELECT');rig.hide_set(False);rig.select_set(True);bpy.context.view_layer.objects.active=rig
bone_count=len(rig.data.bones)
status=bpy.ops.export_scene.smd(collection=collection.name);assert status=={'FINISHED'}
report={'variant':variant,'parent_bone':parent,'skeleton_bones':bone_count,'orb_meshes':3,'original_bounds_m':[list(lo),list(hi)],'uniform_scale':scale}
(ROOT/f'reports/helper_{variant}_fit.json').write_text(json.dumps(report,indent=2));print('HELPER ORBS',json.dumps(report),flush=True)
