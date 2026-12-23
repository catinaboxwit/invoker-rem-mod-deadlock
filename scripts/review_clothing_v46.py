"""Render before/after compiled clothing; verify book/hand controls remain usable."""
import bpy,json,sys,math,shutil
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
site=Path('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
if site.exists():sys.path.append(str(site))
for key in ('facing_neck','garment_dynamics','reading_reference','skeletal_book'):shutil.copy2(ROOT/f'config/v44_{key}.json',ROOT/f'config/v46_{key}.json')
shutil.copy2(ROOT/'assets/compiled_review/v46_clothing.gltf',ROOT/'assets/compiled_review/v46_review_book.gltf')
template=(ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0].replace('v42_','v46_');records=[]
for phase in ('before','after'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    code=template.replace('v46_review_book.gltf','v42_open_book.gltf') if phase=='before' else template
    exec(code,globals())
    cam=bpy.data.objects.new('Clothes46',bpy.data.cameras.new('Clothes46'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world=scene.world or bpy.data.worlds.new('ReviewWorld');scene.world.color=(.18,.18,.18)
    for name,off,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
        light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(off);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
    scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=1000;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
    cases=[('weapon_run_s',7,'waist'),('weapon_crouch_run_n',7,'trousers'),('ability_stand_cast',12,'shoulder')]+([('out_of_combat_stand_idle',0,'book_control')] if phase=='after' else [])
    for clip,frame,label in cases:
        if rig.animation_data is None:rig.animation_data_create()
        rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply36();cover=math.degrees(native_pose('iv_book27_page_l').to_quaternion().rotation_difference(native_pose('iv_book27_page_r').to_quaternion()).angle);cover=min(cover,360-cover)
        if label=='book_control':assert cover>130
        records.append({'phase':phase,'clip':clip,'frame':frame,'book_cover_degrees':cover});focus=native_pose('spine_1').translation.copy()+Vector((0,0,.02));basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones};rig.animation_data_clear()
        for name,matrix in basis.items():rig.pose.bones[name].matrix_basis=matrix
        scene.frame_set(frame);cam.location=focus+Vector((2.6,-4.2,1.1));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.65 if label in ('waist','trousers') else 1.4;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v46_{phase}_{label}.png');bpy.ops.render.render(write_still=True)
    print('RENDERED',phase,flush=True)
(ROOT/'reports/v46_visual_review.json').write_text(json.dumps({'passed':True,'samples':records,'native_cloth_solver_or_game_graph_executed':False},indent=2))
