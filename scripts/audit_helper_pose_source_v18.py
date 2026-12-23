"""Check that the fitted helper really preserves the original dragon deformation."""
import bpy,json
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];scene=bpy.context.scene;scene.render.fps=30
helper=bpy.data.objects['Dragon_Helper_Rig'];before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/dragon/animation_reference/dragon.gltf'))
source=next(o for o in set(bpy.data.objects)-before if o.type=='ARMATURE')
bindings={s.action.name.split('.')[0]:(s.action,s.action_slot) for t in source.animation_data.nla_tracks for s in t.strips}
mesh=bpy.data.objects['Normal_Forged_Spirit_Helper'];config=json.loads((ROOT/'config/v18_dragon_helper.json').read_text());factor=config['uniform_scale']
fit=Matrix.Translation(Vector(config['fit_offset_m']))@Matrix.Scale(factor,4)
source_world=Matrix(config['source_rig_world'])
rest=[mesh.matrix_world@v.co for v in mesh.data.vertices];weights=[[(mesh.vertex_groups[g.group].name.removeprefix('fs_'),g.weight) for g in v.groups] for v in mesh.data.vertices]
source.hide_viewport=False;helper.hide_viewport=False;source.data.pose_position='POSE';helper.data.pose_position='POSE';rows=[]
for kind,frames in [('idle',(0,45,100,190)),('run',(0,15,35,59))]:
 for obj,name in [(source,'forge_spirit_'+kind),(helper,'dragon_'+kind)]:
  binding=bindings[name] if obj==source else (bpy.data.actions[name],bpy.data.actions[name].slots[0])
  obj.animation_data_clear();obj.animation_data_create();obj.animation_data.action,obj.animation_data.action_slot=binding
 scene.frame_set(0);bpy.context.view_layer.update();root0=(source.matrix_world@source.pose.bones['pelvis'].matrix).translation.copy()
 for frame in frames:
  scene.frame_set(frame);bpy.context.view_layer.update();root=(source.matrix_world@source.pose.bones['pelvis'].matrix).translation
  remove=Matrix.Identity(4)
  transforms={b.name:fit@source_world@source.pose.bones[b.name].matrix@(source_world@b.matrix_local).inverted()@fit.inverted() for b in source.data.bones}
  expected=[sum((transforms[n]@p*w for n,w in groups),Vector()) for p,groups in zip(rest,weights)]
  graph=bpy.context.evaluated_depsgraph_get();e=mesh.evaluated_get(graph);data=e.to_mesh();actual=[e.matrix_world@v.co for v in data.vertices];e.to_mesh_clear()
  error=max((a-b).length for a,b in zip(actual,expected));rows.append({'clip':kind,'frame':frame,'maximum_position_error_m':error})
  if error>=.0001:
   print('FIT',list(fit),flush=True)
   for n in ('pelvis','spine_0','head','wing_0_L','tail_2','leg_lower_L'):
    A=fit@source_world@source.pose.bones[n].matrix;B=helper.matrix_world@helper.pose.bones[config['mapping'][n]].matrix
    print(n,'source scale',source.pose.bones[n].scale[:],'position error',(A.translation-B.translation).length,'expected/actual',A.translation[:],B.translation[:],'world scales',A.to_scale()[:],B.to_scale()[:],flush=True)
   print('vertex example',actual[0][:],expected[0][:],weights[0],flush=True)
  assert error<.0001,(kind,frame,error)
report={'passed':True,'samples':rows,'maximum_uniform_fit_skinning_error_m':max(r['maximum_position_error_m'] for r in rows)}
(ROOT/'reports/v18_helper_source_pose_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
