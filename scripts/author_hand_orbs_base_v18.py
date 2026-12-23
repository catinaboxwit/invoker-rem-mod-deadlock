"""Final hero source: original character/garments plus held orbs, no carried dragon."""
import bpy,json,math,re,sys
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
code=(ROOT/'scripts/author_book_drag_v18.py').read_text();exec(code.split("old=bpy.data.objects['Forged_Dragon_Pillow']")[0],globals())
old=bpy.data.objects['Forged_Dragon_Pillow'];collection.objects.unlink(old);old.hide_render=True;old.hide_viewport=True
rig.animation_data_clear();rig.data.pose_position='REST'
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
report={'hero_bones':len(rig.data.bones),'held_orbs':orb_records,'carried_dragon_removed':True,'book_is_separate_native_mesh_source':True}
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_hand_orbs_v18.blend'))
if '--save-only' in sys.argv:
 print('SAVED HERO/HAND ORBS SOURCE; compiled DMX unchanged',flush=True)
 raise SystemExit(0)
exec('# Preserve the closed-mouth native basis'+code.split('# Preserve the closed-mouth native basis')[1],globals())
