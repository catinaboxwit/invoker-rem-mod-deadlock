import bpy,json
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1];rig=bpy.data.objects['Rem_Rig'];rig.animation_data_clear();rig.data.pose_position='REST'
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
report={'hero_bones':len(rig.data.bones),'hero_hand_L_world':list(rig.matrix_world@rig.data.bones['hand_L'].head_local),
 'hero_objects':[(o.name,o.type,list(o.dimensions)) for o in bpy.data.collections['Invoker on Rem'].objects]}
for tag,file in [('book','assets/invoker_persona/parts/invoker_kid_book/invoker_kid_book.gltf'),('dragon','assets/invoker_persona/dragon/animation_reference/dragon.gltf'),('helper','assets/rem/helper/helper_npc.gltf')]:
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/file));objects=set(bpy.data.objects)-before
 arm=next((o for o in objects if o.type=='ARMATURE'),None)
 row={'meshes':[]}
 if arm:
  row['rig']=arm.name;row['world']=[list(r) for r in arm.matrix_world];row['bones']=[(b.name,b.parent.name if b.parent else None) for b in arm.data.bones]
  row['actions']=[(s.action.name,list(s.action.frame_range)) for t in arm.animation_data.nla_tracks for s in t.strips] if arm.animation_data else []
  arm.animation_data_clear();arm.data.pose_position='REST'
 for o in objects:
  if o.type!='MESH':continue
  points=[o.matrix_world@v.co for v in o.data.vertices]
  row['meshes'].append({'name':o.name,'vertices':len(points),'bounds':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]],
                       'materials':[m.name if m else None for m in o.data.materials]})
 report[tag]=row
(ROOT/'reports/v18_asset_inventory.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
