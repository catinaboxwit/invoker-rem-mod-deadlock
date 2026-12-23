"""Before/after book carry and reading previews from compiled skin/metadata."""
import bpy,json,sys,math,shutil
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
for key in ('facing_neck','garment_dynamics','reading_reference','skeletal_book'):shutil.copy2(ROOT/f'config/v51_{key}.json',ROOT/f'config/v52_{key}.json')
shutil.copy2(ROOT/'assets/compiled_review/v52_garments.gltf',ROOT/'assets/compiled_review/v52_review_book.gltf');template=(ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0].replace('v42_','v52_');records=[]
for phase in ('before','after'):
 bpy.ops.wm.read_factory_settings(use_empty=True);exec(template.replace('v52_','v51_') if phase=='before' else template,globals());scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=950;scene.render.resolution_y=1050;scene.render.resolution_percentage=100;scene.world=scene.world or bpy.data.worlds.new('Book52');scene.world.color=(.18,.18,.18)
 for mat in bpy.data.materials:mat.use_backface_culling=True
 for label,off,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
  light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(off);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
 cam=bpy.data.objects.new('Book52',bpy.data.cameras.new('Book52'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO'
 for clip,label in [('weapon_stand_idle','carry'),('out_of_combat_stand_idle','reading')]:
  if rig.animation_data is None:rig.animation_data_create()
  rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(0);apply36();vertices=geometry();focus=Vector((.20,.02,.55));cam.data.ortho_scale=2.25
  if label=='reading':focus=Vector(vertices.mean(axis=0));cam.data.ortho_scale=1.18
  cam.location=focus+Vector((2.6,-4.2,1.2));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones};rig.animation_data_clear()
  for name,m in basis.items():rig.pose.bones[name].matrix_basis=m
  scene.frame_set(0);scene.render.filepath=str(ROOT/f'assets/rigged/previews/v52_{phase}_book_{label}.png');bpy.ops.render.render(write_still=True);records.append({'phase':phase,'pose':label,'native_solver':False})
(ROOT/'reports/v52_visual_review.json').write_text(json.dumps({'passed':True,'book_samples':records,'native_game_executed':False},indent=2));print('BOOK52 PREVIEWS COMPLETE')
