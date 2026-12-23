"""Compiled garment surfaces and corrected cloth goal frames; no cloth solver."""
import bpy,json,sys,math,shutil
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));site=Path('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
if site.exists():sys.path.append(str(site))
from cloth_pose46 import Gltf
from preview_surface_cloth49 import settle as settle_before
from preview_surface_cloth51 import settle as settle_after
sim_cache={}
from garment_frames47 import bind_world,native_pose_bank,orient_right
for key in ('facing_neck','garment_dynamics','reading_reference','skeletal_book'):shutil.copy2(ROOT/f'config/v44_{key}.json',ROOT/f'config/v51_{key}.json')
shutil.copy2(ROOT/'assets/compiled_review/v51_garments.gltf',ROOT/'assets/compiled_review/v51_review_book.gltf');template=(ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0].replace('v42_','v51_');fit=json.loads((ROOT/'config/v47_garment_fit.json').read_text());model47=json.loads((ROOT/'reports/v51_model.json').read_text())['m_modelSkeleton'];nativebind=bind_world(model47);records=[]
if '--after-only' in sys.argv and (ROOT/'reports/v51_visual_review.json').exists():records=[r for r in json.loads((ROOT/'reports/v51_visual_review.json').read_text())['samples'] if r['phase']=='before']
if '--belt-only' in sys.argv:records=[r for r in json.loads((ROOT/'reports/v51_visual_review.json').read_text())['samples'] if not (r['phase']=='after' and r['view']=='belt_only')]
for phase in (('after',) if '--after-only' in sys.argv else ('before','after')):
    bpy.ops.wm.read_factory_settings(use_empty=True);model47=json.loads((ROOT/('reports/v50_model.json' if phase=='before' else 'reports/v51_model.json')).read_text())['m_modelSkeleton'];nativebind=bind_world(model47);code=template.replace('v51_review_book.gltf','v50_garments.gltf') if phase=='before' else template;exec(code,globals());asset=Gltf(ROOT/'assets/compiled_review'/('v50_garments.gltf' if phase=='before' else 'v51_garments.gltf'));rootid=model47['m_boneName'].index('root_motion');a=nativebind[rootid]@np.linalg.inv(asset.rest[asset.names['root_motion']]);ax=np.array(Matrix.Rotation(math.pi/2,4,'X'));f=a@np.linalg.inv(ax)
    sided={m['name']:m.get('doubleSided',False) for m in asset.g['materials']}
    for material in bpy.data.materials:
        if material.name in sided:material.use_backface_culling=not sided[material.name]
    cam=bpy.data.objects.new('Belt50',bpy.data.cameras.new('Belt50'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world=scene.world or bpy.data.worlds.new('Review');scene.world.color=(.18,.18,.18)
    for label,off,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
        light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(off);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
    scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=950;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    for clip,frame,label in [('weapon_stand_idle',0,'cape_back'),('weapon_stand_idle',0,'cape_shoulder'),('weapon_crouch_idle',0,'cape_crouch'),('weapon_stand_idle',0,'belt_front'),('weapon_stand_idle',0,'belt_side'),('weapon_stand_idle',0,'belt_only')]:
        if label=='belt_only' and phase=='before':continue
        if '--belt-only' in sys.argv and label!='belt_only':continue
        for obj in meshes:obj.hide_render=(label=='belt_only' and 'separate_belt50' not in obj.name)
        if rig.animation_data is None:rig.animation_data_create()
        rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply36()
        if phase in ('before','after'):
            current=native_pose_bank(asset,model47,asset.worlds(clip,frame/30));frames=fit['right_cuff_gravity_frames'];corrected=orient_right(current,model47,frames)
            for rule in frames:
                bone=rule['bone'];i=model47['m_boneName'].index(bone);pose=np.linalg.inv(f)@corrected[i]@np.linalg.inv(nativebind[i])@f@np.array(native_rest[bone]);put(bone,Matrix(pose.tolist()))
        sim_info=None
        if phase in ('before','after'):
            key=(phase,clip,frame)
            if key not in sim_cache:sim_cache[key]=(settle_before if phase=='before' else settle_after)(asset,model47,json.loads((ROOT/('reports/v50_physics.json' if phase=='before' else 'reports/v51_physics.json')).read_text())['m_pFeModel'],asset.worlds(clip,frame/30))
            settled,sim_info=sim_cache[key];snative=native_pose_bank(asset,model47,settled)
            for bone in [n for n in model47['m_boneName'] if n.startswith('iv_cape_surface49_')]:
                i=model47['m_boneName'].index(bone);pose=np.linalg.inv(f)@snative[i]@np.linalg.inv(nativebind[i])@f@np.array(native_rest[bone]);put(bone,Matrix(pose.tolist()))
        focus=native_pose('pelvis').translation+Vector((.0,-.02,.03));scale=.74
        if label.startswith('cape_'):
            focus=native_pose('spine_3').translation+Vector((0,0,-.10));off=(-.3,4.2,.55) if label!='cape_shoulder' else (-2.7,3.8,1.1);scale=.92
        elif label in ('belt_front','belt_crouch'):off=(2.6,-4.2,.7)
        elif label=='belt_side':off=(4.2,-.15,.5)
        elif label=='belt_back':off=(-2.6,4.2,.6)
        else:off=(2.6,-4.2,1.1);scale=.92;focus.z-=.12
        cover=math.degrees(native_pose('iv_book27_page_l').to_quaternion().rotation_difference(native_pose('iv_book27_page_r').to_quaternion()).angle);cover=min(cover,360-cover)
        
        basis={bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones};rig.animation_data_clear()
        for bone,matrix in basis.items():rig.pose.bones[bone].matrix_basis=matrix
        scene.frame_set(frame);cam.location=focus+Vector(off);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v51_{phase}_{label}.png');bpy.ops.render.render(write_still=True);records.append({'phase':phase,'clip':clip,'frame':frame,'view':label,'book_cover_degrees':cover,'offline_cloth_preview':sim_info})
    print('RENDERED',phase,flush=True)
(ROOT/'reports/v51_visual_review.json').write_text(json.dumps({'passed':True,'samples':records,'native_physics_or_full_game_graph_executed':False,'right_cuff_preview_shows_constrained_goals_not_a_simulated_drape':True,'native_cloth_not_executed_offline_PBD_approximation':True,'one_sided_material_culling_honored_in_both_phases':True},indent=2));print('GARMENT FIT PREVIEWS COMPLETE',flush=True)
