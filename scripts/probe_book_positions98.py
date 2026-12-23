"""Rapid rigid position/scale search with the pre97 reading orientation."""
import bpy,json,sys,shutil,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
# Use96 to undo the rejected97 book tilt.97's materials are kept in final98.
for key in ('facing_neck','garment_dynamics','reading_reference','skeletal_book'):shutil.copy2(ROOT/f'config/v96_{key}.json',ROOT/f'config/v98_{key}.json')
shutil.copy2(ROOT/'reports/v96_model.json',ROOT/'reports/v98_model.json');shutil.copy2(ROOT/'assets/compiled_review/v96_garments.gltf',ROOT/'assets/compiled_review/v98_review_book.gltf')
template=(ROOT/'scripts/review_facing_neck_v42.py').read_text().split('checks=[]')[0];bpy.ops.wm.read_factory_settings(use_empty=True);exec(template.replace('v42_','v98_'),globals())
bookfaces=[tuple(p.vertices) for p in book.data.polygons if book.material_slots[p.material_index].material.name=='invoker_kid_book'];states=[];basis=None
for clip,frames in [('out_of_combat_stand_idle',[0,10,20,30]),('weapon_to_occ_idle',[30,36])]:
 for frame in frames:
  rig.animation_data.action,rig.animation_data.action_slot=actions[clip];bpy.context.scene.frame_set(frame);apply36();parent=native_pose('pillow_1');rootpoint=native_pose('iv_book27_root').translation;hand=native_pose('hand_R').translation
  if basis is None:basis=parent.to_3x3().inverted() # reference world(Blender)->pillow-local
  ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();bp=np.array([ev.matrix_world@v.co for v in m.vertices]);ev.to_mesh_clear();cp=[];cf=[]
  for obj in meshes:
   if obj is book:continue
   ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();chosen=[p for p in m.polygons if obj.material_slots[p.material_index].material.name in ('persona_cape60','invoker_kid_cape')];off=len(cp);cp.extend(ev.matrix_world@v.co for v in m.vertices);cf.extend(tuple(off+i for i in p.vertices) for p in chosen);ev.to_mesh_clear()
  cape=BVHTree.FromPolygons(cp,cf,all_triangles=True);states.append({'clip':clip,'frame':frame,'points':bp,'pivot':np.array(rootpoint),'rotation':np.array(parent.to_3x3()),'cape':cape,'before':len(BVHTree.FromPolygons(bp,bookfaces,all_triangles=True).overlap(cape))});print('STATE98',clip,frame,'before',states[-1]['before'],'root/hand distance',float((rootpoint-hand).length),flush=True)
 # A reading idle search first; opening is measured for the best finalists.
best=[]
for scale in (1.,.98,.96,.94):
 for forward_mm in (0,10,20,30,40,50,60,80):
  for up_mm in (-40,-20,0,20,40,60):
   for side_mm in (-30,0,30):
    world=Vector((side_mm/1000,-forward_mm/1000,up_mm/1000));local=np.array(basis@world);hits=[]
    for s in states[:4]:
     pp=s['pivot']+scale*(s['points']-s['pivot'])+s['rotation']@local;count=len(BVHTree.FromPolygons(pp,bookfaces,all_triangles=True).overlap(s['cape']));hits.append(count)
    cost=float(np.linalg.norm(local))+.35*(1-scale);best.append({'scale':scale,'forward_mm':forward_mm,'up_mm':up_mm,'side_mm':side_mm,'local_offset_m':local.tolist(),'max_intersections':max(hits),'sum_intersections':sum(hits),'hits':hits,'cost':cost})
 best.sort(key=lambda r:(r['max_intersections'],r['sum_intersections'],r['cost']));best=best[:80];print('BEST98 scale',scale,best[:2],flush=True)
best.sort(key=lambda r:(r['max_intersections']>0,r['cost'] if r['max_intersections']==0 else r['sum_intersections']))
for r in best[:20]:
 r['all_pose_hits']=[]
 for s in states:
  pp=s['pivot']+r['scale']*(s['points']-s['pivot'])+s['rotation']@np.array(r['local_offset_m']);r['all_pose_hits'].append(len(BVHTree.FromPolygons(pp,bookfaces,all_triangles=True).overlap(s['cape'])))
out=ROOT/'reports/build98';out.mkdir(exist_ok=True);(out/'position_probe.json').write_text(json.dumps({'orientation':'unmodified96','states':[{'clip':s['clip'],'frame':s['frame'],'before':s['before']} for s in states],'candidates':best},indent=2));print('PROBE98 COMPLETE',flush=True)
