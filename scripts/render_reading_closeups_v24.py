"""Inspect the two sides of the compiled open tome and its final carry pose."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_open_book_v24.py').read_text().split('checks=[]')[0],globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle'];scene.frame_set(0);apply();fit=json.loads((ROOT/'config/v24_reading_fit.json').read_text());focus=Vector(fit['desired_open_center_world_m']);normal=Vector(fit['page_normal_toward_head']);camera=bpy.data.objects.new('ReadCamera24',bpy.data.cameras.new('ReadCamera24'));scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 l=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(l);l.location=focus+Vector(offset);l.rotation_euler=(focus-l.location).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=850;scene.render.resolution_y=850;scene.render.resolution_percentage=100
def render(name,target,offset,scale):
 camera.location=target+offset;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale;scene.render.filepath=str(ROOT/'assets/rigged/previews'/name);bpy.ops.render.render(write_still=True)
render('v24_book_held_open.png',Vector((0,0,.85)),Vector((2.6,-4.2,2.3)),2.1)
for o in meshes:o.hide_render=o!=book
render('v24_book_hero_side.png',focus,normal*3+Vector((0,0,.2)),1.45);render('v24_book_outer_side.png',focus,-normal*3+Vector((0,0,.2)),1.45)
print('READING SIDES RENDERED',flush=True)
