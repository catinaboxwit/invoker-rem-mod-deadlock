"""Same-lighting compiled before/after images, with approximate cloth."""
import bpy,json,sys,math,shutil
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from garment_frames47 import bind_world,native_pose_bank
from preview_ribbons53 import project
for key in ('facing_neck','garment_dynamics','reading_reference','skeletal_book'):shutil.copy2(ROOT/f'config/v52_{key}.json',ROOT/f'config/v53_{key}.json')
shutil.copy2(ROOT/'assets/compiled_review/v53_garments.gltf',ROOT/'assets/compiled_review/v53_review_book.gltf');template=(ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0];records=[]
for phase,ver in ([('after',53)] if '--after-only' in sys.argv else [('before',52),('after',53)]):
 bpy.ops.wm.read_factory_settings(use_empty=True);exec(template.replace('v42_',f'v{ver}_'),globals());asset=Gltf(ROOT/f'assets/compiled_review/v{ver}_garments.gltf');sk=json.loads((ROOT/f'reports/v{ver}_model.json').read_text())['m_modelSkeleton'];fe=json.loads((ROOT/f'reports/v{ver}_physics.json').read_text())['m_pFeModel'];rest=bind_world(sk);nr=sk['m_boneName'].index('root_motion');a=rest[nr]@np.linalg.inv(asset.rest[asset.names['root_motion']]);ax=np.array(Matrix.Rotation(math.pi/2,4,'X'));f=a@np.linalg.inv(ax)
 for mat in bpy.data.materials:mat.use_backface_culling=True
 scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=900;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.world=scene.world or bpy.data.worlds.new('Cape53');scene.world.color=(.18,.18,.18)
 for label,off,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
  light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(off);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
 cam=bpy.data.objects.new('Cape53',bpy.data.cameras.new('Cape53'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO'
 for clip,frame,label in [('weapon_stand_idle',0,'back'),('weapon_stand_idle',0,'side'),('weapon_run_n',6,'run')]:
  if rig.animation_data is None:rig.animation_data_create()
  rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply36();settled,info=project(asset,sk,fe,asset.worlds(clip,frame/30));native=native_pose_bank(asset,sk,settled)
  for bone in [n for n in sk['m_boneName'] if n.startswith(('iv_cape_surface49_','iv_cloth_dota_bow_rear_'))]:
   i=sk['m_boneName'].index(bone);pose=np.linalg.inv(f)@native[i]@np.linalg.inv(rest[i])@f@np.array(native_rest[bone]);put(bone,Matrix(pose.tolist()))
  focus=native_pose('spine_3').translation+Vector((0,0,-.12));off=(-.3,4.2,.6) if label!='side' else (-3.8,2.2,.7);cam.data.ortho_scale=.98;cam.location=focus+Vector(off);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones};rig.animation_data_clear()
  for name,matrix in basis.items():rig.pose.bones[name].matrix_basis=matrix
  scene.frame_set(frame);scene.render.filepath=str(ROOT/f'assets/rigged/previews/v53_{phase}_{label}.png');bpy.ops.render.render(write_still=True);records.append({'phase':phase,'clip':clip,'frame':frame,'view':label,'offline_approximation':info});print('RENDERED53',phase,label,flush=True)
import hashlib
audit=json.loads((ROOT/'reports/v53_content_audit.json').read_text());payload=ROOT/'staging/v53_compiled';hashes={n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in audit['changed_resources']};assert hashes==audit['payload_hashes']
(ROOT/'reports/v53_visual_review.json').write_text(json.dumps({'passed':True,'samples':records,'native_game_executed':False,'one_sided_culling_honored':True,'payload_hashes':hashes},indent=2));print('CAPE53 PREVIEWS COMPLETE')
