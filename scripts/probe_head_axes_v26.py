import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'scripts/review_book_flex_v25.py').read_text().split("suffix='checks=[]'")[0];exec(source,globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply();h=native_pose('head');print('HEADAXES',list(h.translation),[(axis,list(h.to_quaternion()@Vector(axis))) for axis in [(1,0,0),(0,1,0),(0,0,1)]],flush=True)
mesh=next(o for o in meshes if any(s.material and s.material.name=='invoker_kid_head' for s in o.material_slots));ev=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();used={i for poly in m.polygons if mesh.material_slots[poly.material_index].material.name=='invoker_kid_head' for i in poly.vertices};p=[h.inverted()@(ev.matrix_world@m.vertices[i].co) for i in used];print('HEADLOCALBOUNDS',[(min(v[i] for v in p),max(v[i] for v in p)) for i in range(3)],flush=True);print('NOSETIP',sum(sorted(p,key=lambda v:v.y)[-8:],Vector())/8,flush=True);print('HEADEND',(native_pose('head_end').translation-h.translation)[:],flush=True)
