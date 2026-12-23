"""Review compiled page skin/loop and source-preserved Octarine geometry."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));from audit_v13_mesh import load
from scipy.spatial import cKDTree
scene=bpy.context.scene;scene.render.fps=30
for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/compiled_review/v39_page.gltf'));rig=next(o for o in scene.objects if o.type=='ARMATURE');page=next(o for o in scene.objects if o.type=='MESH');bindings=[(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips];assert len(bindings)==1;action,slot=bindings[0];rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action,rig.animation_data.action_slot=action,slot;start,end=map(round,action.frame_range)
def verts(obj):
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();out=np.array([list(ev.matrix_world@v.co) for v in m.vertices]);ev.to_mesh_clear();return out
motions=[];initial=last=None;maxradius=0.
for frame in range(start,end+1):
 scene.frame_set(frame);a=verts(page);initial=a.copy() if initial is None else initial;last=a.copy();motions.append(float(np.linalg.norm(a-initial,axis=1).max()));maxradius=max(maxradius,float(np.linalg.norm(a,axis=1).max()))
motion=max(motions);loop=float(np.linalg.norm(last-initial,axis=1).max());assert motion>.001,motion;assert loop<.0001,loop;assert .02<maxradius<.04,maxradius
old=load('v35_octarine_core.gltf');new=load('v39_core.gltf');oldpoints=np.array(old[0]['positions']);newpoints=np.concatenate([np.array(r['positions']) for r in new]);error=max(cKDTree(oldpoints).query(newpoints)[0].max(),cKDTree(newpoints).query(oldpoints)[0].max());assert error<1e-6,error;assert sum(len(r['indices']) for r in new)==4464*3
report={'passed':True,'compiled_page_animation':action.name,'compiled_frames':end-start+1,'max_page_vertex_motion_at_unit_radius_m':motion,'loop_seam_error_m':loop,'maximum_animated_page_radius_m':maxradius,'compiled_page_has_real_skin_animation':True,'maximum_octarine_geometry_difference_from_test35_m':float(error),'octarine_triangles':4464,'native_feather_motion_executed':False,'native_lighting_or_particle_engine_executed':False,'live_game_tested':False};(ROOT/'reports/v39_pose_review.json').write_text(json.dumps(report,indent=2));print('PAGE LOOP / CORE GEOMETRY PASSED',report,flush=True)
if '--checks-only' in sys.argv:raise SystemExit(0)
camera=bpy.data.objects.new('Review39',bpy.data.cameras.new('Review39'));scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO';scene.world.color=(.18,.18,.18)
lights=[]
for name,offset,power in [('key',(2,-3,4),300),('fill',(-3,-1,2),160),('rim',(0,3,3),240)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=Vector(offset)*.3;light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power*.06;light.data.size=1.;lights.append(light)
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=850;scene.render.resolution_y=850;scene.render.resolution_percentage=100
camera.location=(.045,-.065,.065);camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=.07;scene.frame_set(start+8);scene.render.filepath=str(ROOT/'assets/rigged/previews/v39_loose_page_flutter.png');bpy.ops.render.render(write_still=True);page.hide_render=True
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/compiled_review/v39_core.gltf'));core_objects=set(bpy.data.objects)-before
# glTF export does not translate the game's pbr.vfx self-illumination keys.
# Reconstruct those exact compiled shader inputs for this offline preview.
params=json.loads((ROOT/'config/v39_core_material.json').read_text());mat=bpy.data.materials['octarine_core_purple'];bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bsdf.inputs['Emission Color'].default_value=(*params['purple_linear_tint'],1.);bsdf.inputs['Emission Strength'].default_value=params['self_illumination_scale']
camera.location=(.38,-.58,.32);camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=.44;scene.render.filepath=str(ROOT/'assets/rigged/previews/v39_octarine_purple.png');bpy.ops.render.render(write_still=True)
print('PREVIEWS SAVED',flush=True)
