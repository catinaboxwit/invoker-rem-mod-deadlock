"""Compare the reported in-game closed book with the targeted native idle."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_open_book_v24.py').read_text().split('checks=[]')[0],globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle'];scene.frame_set(0);apply()
for s in book.data.shape_keys.key_blocks:s.value=0
bpy.context.view_layer.update()
cam=bpy.data.objects.new('Diag25',bpy.data.cameras.new('Diag25'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.1;focus=Vector((0,0,.85));cam.location=focus+Vector((2.6,-4.2,2.3));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();scene.world.color=(.18,.18,.18)
for n,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 l=bpy.data.objects.new(n,bpy.data.lights.new(n,'AREA'));scene.collection.objects.link(l);l.location=focus+Vector(offset);l.rotation_euler=(focus-l.location).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=650;scene.render.resolution_y=650;scene.render.resolution_percentage=100;scene.render.filepath=str(ROOT/'assets/rigged/previews/v25_diagnose_closed_ooc.png');bpy.ops.render.render(write_still=True)
