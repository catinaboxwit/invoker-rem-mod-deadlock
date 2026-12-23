"""Restore the missing Persona collar/bow/tie/hair weights on new render bones.

Open invoker_hand_orbs_v18.blend; preserve the established cape/sleeve mesh setup.
"""
import bpy,json,math,re,sys
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];plan=json.loads((ROOT/'config/runtime_v21_plan.json').read_text());scene=bpy.context.scene
rig=bpy.data.objects['Rem_Rig'];rig.animation_data_clear();rig.data.pose_position='REST'
for orb in ('Quas','Wex','Exort'):
 obj=bpy.data.objects['Held_Orb_'+orb];name='invoker_sprite_'+orb.lower()
 mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
 obj.data.materials.clear();obj.data.materials.append(mat)
 for poly in obj.data.polygons:poly.material_index=0
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
original_bind={b.name:(b.matrix_local.copy(),b.parent.name if b.parent else None) for b in rig.data.bones}
original_geometry={n:[v.co.copy() for v in (bpy.data.objects[n].data.shape_keys.key_blocks[0].data if bpy.data.objects[n].data.shape_keys else bpy.data.objects[n].data.vertices)] for n in ('Invoker_Body','Invoker_Cape','Invoker_Shoulder','Invoker_Hair','Invoker_Sleeves')}
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/full/invoker_kid.gltf'));imported=set(bpy.data.objects)-before
source=next(o for o in imported if o.type=='ARMATURE');source.animation_data_clear();source.data.pose_position='REST'
scope={'__name__':'garment_reference','__file__':str(ROOT/'scripts/build_invoker_rem.py')}
exec((ROOT/'scripts/build_invoker_rem.py').read_text().split('bpy.ops.wm.read_factory_settings')[0],scope)
scope['common']=set(source.data.bones.keys())&set(rig.data.bones.keys())
fit={n:scope['frame_transform'](n,source,rig) for n in scope['common']}
original_names=[b.name for b in source.data.bones if b.name.startswith(('cape_collar_','bow_rear_','tie_','cowlick_'))]
mapping={n:'iv_cloth_dota_'+n for n in original_names};assert len(mapping)==15
transforms={};parents={};lengths={}
for name,target in mapping.items():
 bone=source.data.bones[name];anchor=scope['fit_anchor'](name,source)
 world=fit[anchor]@source.matrix_world@bone.matrix_local
 frame=world.to_quaternion().to_matrix().to_4x4();frame.translation=world.translation
 transforms[target]=rig.matrix_world.inverted()@frame
 parent=bone.parent
 while parent and parent.name not in mapping and parent.name not in rig.data.bones:parent=parent.parent
 parents[target]=mapping.get(parent.name,parent.name) if parent else 'spine_3'
 lengths[target]=max(.008,(fit[anchor]@source.matrix_world@bone.tail_local-world.translation).length)
bpy.ops.object.select_all(action='DESELECT');rig.hide_set(False);rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for name,frame in transforms.items():
 bone=rig.data.edit_bones.new(name);bone.matrix=frame;bone.length=lengths[name];bone.use_connect=False
for name,parent in parents.items():rig.data.edit_bones[name].parent=rig.data.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
part_reports=[]
for part in ('cape','shoulder','hair'):
 target=bpy.data.objects['Invoker_'+part.title()];before=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(ROOT/f'assets/invoker_persona/parts/invoker_kid_{part}/invoker_kid_{part}.gltf'))
 objects=set(bpy.data.objects)-before;donor=max((o for o in objects if o.type=='MESH'),key=lambda o:len(o.data.vertices));assert len(donor.data.vertices)==len(target.data.vertices)
 names={g.index:g.name for g in donor.vertex_groups};changed=[];error=0.;restored=0.
 for v in donor.data.vertices:
  assignments=[(names[g.group],g.weight) for g in v.groups if g.weight>1e-8]
  if not any(n in mapping for n,w in assignments):continue
  total=sum(w for n,w in assignments);expected=Vector();weights={}
  for name,w in assignments:
   w/=total;expected+=(fit[scope['fit_anchor'](name,source)]@donor.matrix_world@v.co)*w
   dest=mapping[name] if name in mapping else scope['target_name'](name,rig)[0]
   weights[dest]=weights.get(dest,0.)+w
  error=max(error,(expected-target.matrix_world@original_geometry[target.name][v.index]).length)
  kept=sorted(weights.items(),key=lambda r:-r[1])[:4];norm=sum(w for n,w in kept)
  for group in target.vertex_groups:group.remove([v.index])
  for name,w in kept:
   group=target.vertex_groups.get(name) or target.vertex_groups.new(name=name);group.add([v.index],w/norm,'REPLACE')
  restored+=sum(w/norm for n,w in kept if n in transforms);changed.append(v.index)
 assert error<1e-4,(part,error)
 part_reports.append({'part':part,'changed_vertices':len(changed),'vertex_ids':changed,'fit_error_m':error,'restored_cloth_weight_sum':restored})
 for o in objects:bpy.data.objects.remove(o,do_unlink=True)
for o in imported:bpy.data.objects.remove(o,do_unlink=True)
for name,(matrix,parent) in original_bind.items():
 assert (rig.data.bones[name].parent.name if rig.data.bones[name].parent else None)==parent
 assert max(abs(matrix[i][j]-rig.data.bones[name].matrix_local[i][j]) for i in range(4) for j in range(4))<1e-6
for name,points in original_geometry.items():
 obj=bpy.data.objects[name];current=obj.data.shape_keys.key_blocks[0].data if obj.data.shape_keys else obj.data.vertices
 assert max((v.co-p).length for v,p in zip(current,points))==0
report={'mapping':mapping,'parents':parents,'new_render_bones':len(mapping),'original_bone_count':len(original_bind),'new_bone_count':len(rig.data.bones),'parts':part_reports,
 'all_original_bind_frames_parents_preserved':True,'all_rest_mesh_positions_preserved':True,'existing_sleeves_preserved':True,'cape_unchanged_except_original_bow_vertices':True,
 'neck':{'head_parent':'neck_0','head_bind_offset_source':list(rig.data.bones['neck_0'].matrix_local.inverted()@rig.data.bones['head'].head_local*39.37007874015748),
         'neck_parent':'spine_3','neck_bind_offset_source':list(rig.data.bones['spine_3'].matrix_local.inverted()@rig.data.bones['neck_0'].head_local*39.37007874015748)},
 'bone_world_positions_m':{n:list(rig.matrix_world@rig.data.bones[n].head_local) for n in transforms},
 'bone_lengths_m':lengths}
(ROOT/'config/v21_garment_authoring.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_garments_v21.blend'))
# Reuse the identical native export and closed-mouth basis recipe.
collection=bpy.data.collections['Invoker on Rem']
code=(ROOT/'scripts/author_book_drag_v18.py').read_text();exec('# Preserve the closed-mouth native basis'+code.split('# Preserve the closed-mouth native basis')[1],globals())
print('RESTORED DOTA GARMENT WEIGHTS',json.dumps({k:v for k,v in report.items() if k not in ('parts','bone_world_positions_m')},default=str),flush=True)
