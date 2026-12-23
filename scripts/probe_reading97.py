"""Find a small book-only clearance offset using reconstructed compiled poses."""
import bpy,json,sys,shutil,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
for key in ('facing_neck','garment_dynamics','reading_reference','skeletal_book'):shutil.copy2(ROOT/f'config/v96_{key}.json',ROOT/f'config/v97_{key}.json')
shutil.copy2(ROOT/'assets/compiled_review/v97_garments.gltf',ROOT/'assets/compiled_review/v97_review_book.gltf');template=(ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0];bpy.ops.wm.read_factory_settings(use_empty=True);exec(template.replace('v42_','v97_'),globals())
bookfaces=[tuple(p.vertices) for p in book.data.polygons if book.material_slots[p.material_index].material.name in ('invoker_kid_book','case_straps22','case_buckles22')]
def cape_triangles():
 points=[];faces=[]
 for obj in meshes:
  if obj is book:continue
  deps=bpy.context.evaluated_depsgraph_get();ev=obj.evaluated_get(deps);m=ev.to_mesh();selected=[p for p in m.polygons if obj.material_slots[p.material_index].material.name in ('persona_cape60','invoker_kid_cape')];offset=len(points);points.extend(ev.matrix_world@v.co for v in m.vertices);faces.extend(tuple(offset+i for i in p.vertices) for p in selected);ev.to_mesh_clear()
 return points,faces
def measure():
 ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();points=[ev.matrix_world@v.co for v in m.vertices];ev.to_mesh_clear();ct,cf=cape_triangles();a=BVHTree.FromPolygons(points,bookfaces,all_triangles=True);b=BVHTree.FromPolygons(ct,cf,all_triangles=True);return len(a.overlap(b))
records=[];direction=None
for clip,frames in [('out_of_combat_stand_idle',[0,10,20,30,40,50]),('weapon_to_occ_idle',[24,30,36,42])]:
 for frame in frames:
  rig.animation_data_create();rig.animation_data.action,rig.animation_data.action_slot=actions[clip];bpy.context.scene.frame_set(frame);apply36();parent=native_pose('pillow_1')
  if direction is None:direction=parent.to_3x3().inverted()@Vector((1,0,0))
  baseline={name:native_pose(name).copy() for name in names};row={'clip':clip,'frame':frame,'before':measure(),'trials':[]}
  for mm in (10,15,20,25,30):
   delta=parent.to_3x3()@direction*(mm/1000)
   for name,mat in baseline.items():m=mat.copy();m.translation+=delta;put(name,m)
   row['trials'].append({'offset_mm':mm,'intersections':measure()})
  for name,m in baseline.items():put(name,m)
  records.append(row);print('READING97',row,flush=True)
(ROOT/'reports/build97/reading_probe.json').write_text(json.dumps({'direction_pillow1_local':list(direction),'samples':records,'limit':'BVH crossings of reconstructed poses; native cloth not simulated'},indent=2));print('READING97 PROBE COMPLETE',flush=True)
