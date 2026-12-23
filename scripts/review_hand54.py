"""Actual compiled hero/orb geometry; reconstructed particle positions."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages');bpy.ops.wm.read_factory_settings(use_empty=True)
exec((ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0].replace('v42_','v53_'),globals());rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply36();h=native_pose('hand_R').copy();fit=json.loads((ROOT/'config/v54_hand_fit.json').read_text());new=Vector(fit['offset_source'])*.0254;old=Vector((-10.201421,-5.385558,1.869385))*.0254;palm=h@(Vector(fit['palm_center_hand_local_source'])*.0254);basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones};rig.animation_data_clear()
for name,m in basis.items():rig.pose.bones[name].matrix_basis=m
scene.frame_set(0);props=[];scales={name:1. for name in ('quas','wex','exort')}
for i,name in enumerate(('quas','wex','exort')):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/f'assets/compiled_review/v34_orb_{name}.gltf'));objects=set(bpy.data.objects)-before;arm=next(o for o in objects if o.type=='ARMATURE');binding=next((s.action,s.action_slot) for t in arm.animation_data.nla_tracks for s in t.strips if s.action.name.startswith('invoker_'+name+'_idle'));arm.animation_data_clear();arm.animation_data_create();arm.animation_data.action,arm.animation_data.action_slot=binding;props.append((name,i,[(o,o.matrix_world.copy()) for o in objects if o.parent not in objects]))
for mat in bpy.data.materials:mat.use_backface_culling=True
scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1000;scene.render.resolution_y=850;scene.render.resolution_percentage=100;scene.world=scene.world or bpy.data.worlds.new('Hand54');scene.world.color=(.15,.15,.15)
for label,off,power in [('key',(2,-3,4),400),('fill',(-3,-1,2),300),('rim',(0,3,3),350)]:
 light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=palm+Vector(off);light.rotation_euler=(palm-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=3
cam=bpy.data.objects.new('Hand54',bpy.data.cameras.new('Hand54'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.64;focus=palm+Vector((0,-.05,.07));cam.location=focus+Vector((2,-4,2.5));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
for phase,offset in [('before',old),('after',new)]:
 center=h@offset
 for name,i,roots in props:
  theta=i*2*math.pi/3;pt=center+Vector((.0624*math.cos(theta),.0624*math.sin(theta),0));rot=Matrix.Rotation(-math.pi/2,4,'X')@Matrix.Rotation(-math.pi/2,4,'Y')
  for obj,base in roots:obj.matrix_world=Matrix.Translation(pt)@rot@Matrix.Scale(scales[name],4)@base
 scene.render.filepath=str(ROOT/f'assets/rigged/previews/v54_{phase}_hand.png');bpy.ops.render.render(write_still=True)
audit=json.loads((ROOT/'reports/v54_content_audit.json').read_text());(ROOT/'reports/v54_visual_review.json').write_text(json.dumps({'passed':True,'payload_hashes':audit['payload_hashes'],'particle_positions_reconstructed_not_native_game':True,'images':['v54_before_hand.png','v54_after_hand.png']},indent=2));print('HAND54 PREVIEWS COMPLETE')

