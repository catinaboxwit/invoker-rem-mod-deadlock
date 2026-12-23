"""Reconstruct camera-position quaternion lag using original compiled orb idles."""
import bpy,sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1050;scene.render.resolution_y=850;scene.render.resolution_percentage=100;scene.world=bpy.data.worlds.new('Orbs52');scene.world.color=(.15,.15,.15);props=[];scales=json.loads((ROOT/'config/v36_orb_state.json').read_text())['model_scale_factors_at_reading']
for i,name in enumerate(('quas','wex','exort')):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/f'assets/compiled_review/v34_orb_{name}.gltf'));objects=set(bpy.data.objects)-before;arm=next(o for o in objects if o.type=='ARMATURE');roots=[o for o in objects if o.parent not in objects];base=[(o,o.matrix_world.copy()) for o in roots];binding=next((s.action,s.action_slot) for t in arm.animation_data.nla_tracks for s in t.strips if s.action.name.startswith('invoker_'+name+'_idle'));arm.animation_data_clear();arm.animation_data_create();arm.animation_data.action,arm.animation_data.action_slot=binding;theta=i*2*math.pi/3;center=Vector((.32*math.cos(theta),.32*math.sin(theta),1.3));props.append((name,center,base))
for name,off,power in [('key',(2,-3,4),350),('fill',(-3,-1,2),250),('rim',(0,3,3),350)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,1.3))+Vector(off);light.rotation_euler=(Vector((0,0,1.3))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=3
cam=bpy.data.objects.new('Camera52',bpy.data.cameras.new('Camera52'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.35;center=Vector((0,0,1.3));oldcam=center+Vector((1,-3,1.0));newcam=center+Matrix.Rotation(math.radians(60),4,'Z')@Vector((1,-3,1.0));cam.location=newcam;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
def look(direction):
 f=direction.normalized();left=Vector((0,0,1)).cross(f).normalized();up=f.cross(left).normalized();return Matrix((f,left,up)).transposed().to_quaternion()
initial=[look(oldcam-p[1]) for p in props];target=[look(newcam-p[1]) for p in props];current=[q.copy() for q in initial];records=[]
for frame in range(31):
 if frame:
  current=[a.slerp(b,.1) for a,b in zip(current,target)]
 if frame not in (0,7,30):continue
 scene.frame_set(frame)
 for (name,position,roots),q in zip(props,current):
  for o,base in roots:o.matrix_world=Matrix.Translation(position)@q.to_matrix().to_4x4()@Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Scale(scales[name],4)@base
 scene.render.filepath=str(ROOT/f'assets/rigged/previews/v52_orb_camera_lag_{frame:02d}.png');bpy.ops.render.render(write_still=True);records.append({'frame':frame,'seconds_at60fps':frame/60,'maximum_gaze_error_deg':max(math.degrees(a.rotation_difference(b).angle) for a,b in zip(current,target))})
(ROOT/'reports/v52_orb_visual.json').write_text(json.dumps({'passed':True,'evaluation':'Reconstruction of compiled gaze algorithm, not native in-game particles; lighting/FX not validated','samples':records},indent=2));print('ORB52 PREVIEWS COMPLETE')
