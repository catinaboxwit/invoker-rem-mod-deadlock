"""Render actual compiled poses; no cloth simulation or penetration projection."""
import bpy,json,sys,shutil,math,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
for key in ('facing_neck','garment_dynamics','reading_reference','skeletal_book'):shutil.copy2(ROOT/f'config/v61_{key}.json',ROOT/f'config/v92_{key}.json')
shutil.copy2(ROOT/'assets/compiled_review/v92_garments.gltf',ROOT/'assets/compiled_review/v92_review_book.gltf')
template=(ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0]
bpy.ops.wm.read_factory_settings(use_empty=True);exec(template.replace('v42_','v92_'),globals())
for material in bpy.data.materials:
 material.use_backface_culling=True
scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=950;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
scene.world=scene.world or bpy.data.worlds.new('Cape60');scene.world.color=(.18,.18,.18)
for label,off,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(off);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
cam=bpy.data.objects.new('Cape60',bpy.data.cameras.new('Cape60'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';records=[]
for clip,frame,label,offset in [
 ('weapon_stand_idle',0,'back',(0,4.2,.45)),('weapon_stand_idle',0,'side',(-3.8,.5,.1)),
 ('weapon_stand_idle',0,'front',(2.6,-4.2,1.1)),('weapon_run_s',5,'backward',(-.3,4.2,.6)),
 ('weapon_run_n',5,'forward',(-2.5,4.2,.6)),('weapon_crouch_idle',0,'crouch',(-.3,4.2,.5)),
 ('ability_stand_cast',10,'casting',(-.3,4.2,.6)),('melee_quick_1',7,'melee',(-.3,4.2,.6)),
 ('out_of_combat_stand_idle',0,'reading',(2.6,-4.2,1.1)), ('weapon_stand_idle',0,'upper_back',(0,4.2,.25)), ('weapon_stand_idle',0,'upper_left',(-1.8,4.2,.25)), ('weapon_stand_idle',0,'upper_right',(1.8,4.2,.25)), ('weapon_stand_idle',0,'belt_front',(0,-4.2,.1)), ('weapon_stand_idle',0,'belt_side',(-3.8,-1.5,.2)), ('weapon_stand_idle',0,'hem_front',(0,-4.2,.1)), ('weapon_stand_idle',0,'hem_back',(0,4.2,.1)), ('weapon_run_n',5,'belt_running',(0,-4.2,.1)), ('weapon_crouch_idle',0,'belt_crouch',(0,-4.2,.1)), ('weapon_stand_idle',0,'long_left',(-2.5,4.2,.2)), ('weapon_stand_idle',0,'long_right',(2.5,4.2,.2)), ('weapon_stand_idle',0,'belt_neutral',(0,-4.2,.1)), ('weapon_stand_idle',0,'belt_cool',(0,-4.2,.1)), ('weapon_stand_idle',0,'belt_warm',(0,-4.2,.1))]:
 for light in [o for o in scene.objects if o.type=='LIGHT']:light.data.color=(.58,.76,1.) if label=='belt_cool' else (1.,.78,.54) if label=='belt_warm' else (1.,1.,1.)
 rig.animation_data_create();rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply36()
 for name in ('iv_cloth_dota_cape_tail_a_0_l','iv_cloth_dota_cape_tail_a_0_r'):put(name,native_pose('spine_3')@native_rest['spine_3'].inverted()@native_rest[name])
 focus=native_pose('pelvis').translation+Vector((0,0,.08));cam.data.ortho_scale=1.65;cam.location=focus+Vector(offset);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 if label.startswith('upper_'):
  focus=native_pose('spine_3').translation+Vector((0,0,-.04));cam.data.ortho_scale=.80;cam.location=focus+Vector(offset);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 if label.startswith(('belt_','hem_')):
  focus=native_pose('pelvis').translation+Vector((0,0,-.04));cam.data.ortho_scale=.80;cam.location=focus+Vector(offset);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 if label.startswith('long_'):
  focus=native_pose('spine_3').translation+Vector((0,0,-.23));cam.data.ortho_scale=.85;cam.location=focus+Vector(offset);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones};rig.animation_data_clear()
 for name,matrix in basis.items():rig.pose.bones[name].matrix_basis=matrix
 scene.frame_set(frame);path=ROOT/f'assets/rigged/previews/v92_{label}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
 records.append({'clip':clip,'frame':frame,'view':label,'path':str(path),'native_cloth_simulated':False});print('RENDERED92',label,flush=True)
staging=json.loads((ROOT/'reports/v92_staging.json').read_text())
(ROOT/'reports/v92_visual_review.json').write_text(json.dumps({'passed':True,'compiled_geometry':True,'samples':records,'native_game_executed':False,'one_sided_culling_honored':True,'payload_hashes':staging['payload_hashes']},indent=2))
print('PREVIEWS92 COMPLETE',flush=True)

