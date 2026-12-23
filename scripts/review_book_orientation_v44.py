"""Render the actual compiled mesh with its native book constraint reconstructed."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0].replace('v42_','v44_'),globals())
materials=[s.material.name if s.material else '' for s in book.material_slots];corefaces=[tuple(p.vertices) for p in book.data.polygons if materials[p.material_index]=='invoker_kid_book'];bandgroups={g.index for g in book.vertex_groups if g.name.startswith(('iv_book27_','iv_strap36_','iv_band36_'))};bandids={v.index for v in book.data.vertices if sum(g.weight for g in v.groups if g.group in bandgroups)>.5};bandfaces=[tuple(p.vertices) for p in book.data.polygons if materials[p.material_index]=='case_straps22' and all(i in bandids for i in p.vertices)];records=[]
for clip,frame in [('weapon_stand_idle',0),('weapon_to_occ_idle',15),('weapon_to_occ_idle',22),('weapon_to_occ_idle',26),('weapon_to_occ_idle',30),('weapon_to_occ_idle',34),('out_of_combat_stand_idle',0)]:
    rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);z,w,u=apply36();ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();vertices=[ev.matrix_world@v.co for v in mesh.vertices];ev.to_mesh_clear();coretree=BVHTree.FromPolygons(vertices,corefaces,all_triangles=True);bandtree=BVHTree.FromPolygons(vertices,bandfaces,all_triangles=True);overlap=bandtree.overlap(coretree);a=math.degrees(native_pose('iv_book27_page_l').to_quaternion().rotation_difference(native_pose('iv_book27_page_r').to_quaternion()).angle);a=min(a,360-a);assert not overlap,(clip,frame,len(overlap))
    if clip=='out_of_combat_stand_idle':assert a>130
    if clip=='weapon_stand_idle' or (clip=='weapon_to_occ_idle' and frame<=15):assert a<.2
    records.append({'clip':clip,'frame':frame,'clock':z,'cover_separation_degrees':a,'strap_core_intersections':len(overlap)})
(ROOT/'reports/v44_pose_review.json').write_text(json.dumps({'passed':True,'samples':records,'native_full_game_graph_or_physics_executed':False},indent=2));print('COMPILED BOOK / STRAP CHECKS PASSED',flush=True)
cam=bpy.data.objects.new('Book44',bpy.data.cameras.new('Book44'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for label,off,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
    light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(off);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=950;scene.render.resolution_y=950;scene.render.resolution_percentage=100
for clip,frame,label in [('weapon_stand_idle',0,'closed'),('weapon_to_occ_idle',26,'opening'),('out_of_combat_stand_idle',0,'open')]:
    if rig.animation_data is None:rig.animation_data_create()
    rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply36();checked=geometry();basis={bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones};rig.animation_data_clear()
    for name,matrix in basis.items():rig.pose.bones[name].matrix_basis=matrix
    scene.frame_set(frame);assert np.max(np.linalg.norm(geometry()-checked,axis=1))<.001;focus=Vector(geometry().mean(0));cam.location=focus+Vector((2.6,-4.2,3.2));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.05;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v44_book_{label}.png');bpy.ops.render.render(write_still=True)
print('BOOK PREVIEWS SAVED',flush=True)
