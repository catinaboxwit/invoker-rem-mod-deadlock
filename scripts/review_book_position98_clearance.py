"""Review final compiled poses and record book/cape intersections before renders."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
code=(root/'scripts/review_book_position98.py').read_text()
probe='''from mathutils.bvhtree import BVHTree
bookfaces98=[tuple(p.vertices) for p in book.data.polygons if book.material_slots[p.material_index].material.name=='invoker_kid_book']
reading_checks98=[]
for clip98,frames98 in [('out_of_combat_stand_idle',[0,5,10,15,20,25,30,35]),('weapon_to_occ_idle',[24,30,36])]:
 for frame98 in frames98:
  rig.animation_data.action,rig.animation_data.action_slot=actions[clip98];bpy.context.scene.frame_set(frame98);apply36();ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();bp=[ev.matrix_world@v.co for v in m.vertices];ev.to_mesh_clear();cp=[];cf=[]
  for obj in meshes:
   if obj is book:continue
   ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();selected=[p for p in m.polygons if obj.material_slots[p.material_index].material.name in ('persona_cape60','invoker_kid_cape')];offset=len(cp);cp.extend(ev.matrix_world@v.co for v in m.vertices);cf.extend(tuple(offset+i for i in p.vertices) for p in selected);ev.to_mesh_clear()
  hits=BVHTree.FromPolygons(bp,bookfaces98,all_triangles=True).overlap(BVHTree.FromPolygons(cp,cf,all_triangles=True));row={'clip':clip98,'frame':frame98,'book_cape_triangle_intersections':len(hits)};reading_checks98.append(row);print('FINAL READING98',row,flush=True)
(ROOT/'reports/build98/reading_clearance.json').write_text(json.dumps({'samples':reading_checks98,'native_cloth_simulated':False,'limit':'Sampled reconstructed skeletal poses; native animated cloth/game rendering needs review.'},indent=2))
'''
code=code.replace('for material in bpy.data.materials:',probe+'\nfor material in bpy.data.materials:');exec(compile(code,str(root/'scripts/review_book_position98.py'),'exec'),globals())
