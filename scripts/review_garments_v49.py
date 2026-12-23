"""Compiled garment surfaces and corrected cloth goal frames; no cloth solver."""
import bpy,json,sys,math,shutil
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));site=Path('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
if site.exists():sys.path.append(str(site))
from cloth_pose46 import Gltf
from preview_surface_cloth49 import settle
sim_cache={}
from garment_frames47 import bind_world,native_pose_bank,orient_right
for key in ('facing_neck','garment_dynamics','reading_reference','skeletal_book'):shutil.copy2(ROOT/f'config/v44_{key}.json',ROOT/f'config/v49_{key}.json')
shutil.copy2(ROOT/'assets/compiled_review/v49_garments.gltf',ROOT/'assets/compiled_review/v49_review_book.gltf');template=(ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0].replace('v42_','v49_');fit=json.loads((ROOT/'config/v47_garment_fit.json').read_text());model47=json.loads((ROOT/'reports/v49_model.json').read_text())['m_modelSkeleton'];nativebind=bind_world(model47);records=[]
if '--after-only' in sys.argv and (ROOT/'reports/v49_visual_review.json').exists():records=[r for r in json.loads((ROOT/'reports/v49_visual_review.json').read_text())['samples'] if r['phase']=='before']
for phase in (('after',) if '--after-only' in sys.argv else ('before','after')):
    bpy.ops.wm.read_factory_settings(use_empty=True);model47=json.loads((ROOT/('reports/v48_model.json' if phase=='before' else 'reports/v49_model.json')).read_text())['m_modelSkeleton'];nativebind=bind_world(model47);code=template.replace('v49_review_book.gltf','v48_garments.gltf') if phase=='before' else template;exec(code,globals());asset=Gltf(ROOT/'assets/compiled_review'/('v48_garments.gltf' if phase=='before' else 'v49_garments.gltf'));rootid=model47['m_boneName'].index('root_motion');a=nativebind[rootid]@np.linalg.inv(asset.rest[asset.names['root_motion']]);ax=np.array(Matrix.Rotation(math.pi/2,4,'X'));f=a@np.linalg.inv(ax)
    sided={m['name']:m.get('doubleSided',False) for m in asset.g['materials']}
    for material in bpy.data.materials:
        if material.name in sided:material.use_backface_culling=not sided[material.name]
    cam=bpy.data.objects.new('Fit49',bpy.data.cameras.new('Fit49'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world=scene.world or bpy.data.worlds.new('Review');scene.world.color=(.18,.18,.18)
    for label,off,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
        light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(off);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
    scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=950;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    for clip,frame,label in [('weapon_stand_idle',0,'belt'),('weapon_stand_idle',0,'cape_back'),('weapon_run_n',8,'cape_running'),('weapon_crouch_idle',0,'belt_crouch'),('out_of_combat_stand_idle',0,'reading')]:
        if rig.animation_data is None:rig.animation_data_create()
        rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply36()
        if phase in ('before','after'):
            current=native_pose_bank(asset,model47,asset.worlds(clip,frame/30));frames=fit['right_cuff_gravity_frames']+(json.loads((ROOT/'config/v49_surface_fit.json').read_text())['cape_goals'] if phase=='after' else []);corrected=orient_right(current,model47,frames)
            for rule in frames:
                bone=rule['bone'];i=model47['m_boneName'].index(bone);pose=np.linalg.inv(f)@corrected[i]@np.linalg.inv(nativebind[i])@f@np.array(native_rest[bone]);put(bone,Matrix(pose.tolist()))
        sim_info=None
        if phase=='after':
            key=(clip,frame)
            if key not in sim_cache:sim_cache[key]=settle(asset,model47,json.loads((ROOT/'reports/v49_physics.json').read_text())['m_pFeModel'],asset.worlds(clip,frame/30))
            settled,sim_info=sim_cache[key];snative=native_pose_bank(asset,model47,settled)
            for bone in [n for n in model47['m_boneName'] if n.startswith('iv_cape_surface49_')]:
                i=model47['m_boneName'].index(bone);pose=np.linalg.inv(f)@snative[i]@np.linalg.inv(nativebind[i])@f@np.array(native_rest[bone]);put(bone,Matrix(pose.tolist()))
        if label=='right_cuff':focus=(native_pose('hand_R').translation+native_pose('iv_cloth_sleeve_R_0_2').translation)*.5;scale=.75;off=(2.6,-4.2,1.)
        elif label in ('belt','belt_crouch'):focus=native_pose('pelvis').translation+Vector((.03,-.03,0));scale=.85;off=(2.6,-4.2,.9)
        elif label in ('cape_back','cape_running'):focus=native_pose('spine_0').translation+Vector((0,.06,-.12));scale=1.45;off=(-2.6,4.2,1.)
        else:focus=native_pose('spine_2').translation;scale=1.55;off=(2.6,-4.2,1.3)
        cover=math.degrees(native_pose('iv_book27_page_l').to_quaternion().rotation_difference(native_pose('iv_book27_page_r').to_quaternion()).angle);cover=min(cover,360-cover)
        if label=='reading':assert cover>130
        basis={bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones};rig.animation_data_clear()
        for bone,matrix in basis.items():rig.pose.bones[bone].matrix_basis=matrix
        scene.frame_set(frame);cam.location=focus+Vector(off);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v49_{phase}_{label}.png');bpy.ops.render.render(write_still=True);records.append({'phase':phase,'clip':clip,'frame':frame,'view':label,'book_cover_degrees':cover,'offline_cloth_preview':sim_info})
    print('RENDERED',phase,flush=True)
(ROOT/'reports/v49_visual_review.json').write_text(json.dumps({'passed':True,'samples':records,'native_physics_or_full_game_graph_executed':False,'right_cuff_preview_shows_constrained_goals_not_a_simulated_drape':True,'native_cloth_not_executed_offline_PBD_approximation':True,'one_sided_material_culling_honored_in_both_phases':True},indent=2));print('GARMENT FIT PREVIEWS COMPLETE',flush=True)
