"""Export retimed Persona motions with baked IK goals, no facial skeleton override."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Quaternion
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'))
import io_scene_valvesource2 as exporter
from io_scene_valvesource2 import utils
exporter.register();plan_path=Path(sys.argv[sys.argv.index('--plan')+1]) if '--plan' in sys.argv else ROOT/'config/runtime_v9_plan.json';plan=json.loads(plan_path.read_text());done=set();report=[]
for obj in bpy.context.scene.objects:
 if obj.type=='MESH':obj.hide_viewport=True
rig_world=bpy.data.objects['Rem_Rig'].matrix_world.copy()
for row in plan['clips']:
 if '--only-idle' in sys.argv and 'Idle' not in row['action']:continue
 if '--only-jump' in sys.argv and row['action']!='Invoker_DoubleJump_Tornado':continue
 if row['dmx'] in done:continue
 done.add(row['dmx']);scene=bpy.context.scene;rig=bpy.data.objects['Rem_Rig'];rig.data.pose_position='POSE'
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_viewport=True
 rig.animation_data_clear()
 for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
 rig.animation_data_create();source=bpy.data.actions[row['action']];rig.animation_data.action=source;rig.animation_data.action_slot=source.slots[0]
 rig.matrix_world=rig_world;first,last=source.frame_range;poses=[]
 source_cache={}
 if plan.get('stability_mode'):
  # Sample existing integer keys, then interpolate quaternion rotations with
  # shortest-arc SLERP. Component-wise Bezier interpolation can flip rotations.
  start=max(first,row.get('source_start',first));end=min(last,round(row.get('source_end',last)))
  for f in range(math.floor(start),math.ceil(end)+1):
   scene.frame_set(f);bpy.context.view_layer.update();source_cache[f]={b.name:b.matrix_basis.decompose() for b in rig.pose.bones}
 for i in range(row['frames']):
  u=i/(row['frames']-1)
  if plan.get('stability_mode'):
   f=start+(end-start)*u
   if row['source_policy']=='jump_burst':f=start+(end-start)*min(1.,i/row['fps']/row['active_duration'])
   a=max(math.floor(start),min(math.floor(f),math.ceil(end)));b=min(a+1,math.ceil(end));t=f-a
   scene.frame_set(int(first))
   for n in source_cache[a]:
    l0,q0,s0=source_cache[a][n];l1,q1,s1=source_cache[b][n];l=l0.lerp(l1,t);q=q0.slerp(q1,t);s=s0.lerp(s1,t)
    if row.get('cyclic'):
     la,qa,sa=source_cache[math.floor(start)][n];lb,qb,sb=source_cache[math.ceil(end)][n]
     l-=u*(lb-la);correction=qa@qb.inverted();identity=correction.copy();identity.w=1.;identity.x=identity.y=identity.z=0.;q=identity.slerp(correction,u)@q;s-=u*(sb-sa)
    bone=rig.pose.bones[n];bone.rotation_mode='QUATERNION';bone.location=l;bone.rotation_quaternion=q;bone.scale=s
   bpy.context.view_layer.update()
  else:
   f=first+(last-first)*u;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
  # Match Rem's stock pre-IK FollowBone chain. Otherwise that chain moves
  # the parent of weaponHand_R after the clip has baked its hand goal.
  pivot=rig.pose.bones['weaponPivot'].matrix.copy();pivot.translation=rig.pose.bones['spine_3'].matrix.translation
  rig.pose.bones['weaponPivot'].matrix=pivot;bpy.context.view_layer.update()
  rig.pose.bones['weapon'].matrix=rig.pose.bones['attachHand_R'].matrix.copy();bpy.context.view_layer.update()
  # Retiming interpolates FK rotations and model-space goal tracks
  # differently. Recompute goals at the final clip sample times.
  goals={n:rig.pose.bones[e].matrix.copy() for n,e in {'leg_L_IKTARGET':'ankle_L','leg_R_IKTARGET':'ankle_R','weaponHand_L':'hand_L','weaponHand_R':'hand_R'}.items()}
  for n,m in goals.items():rig.pose.bones[n].matrix=m
  bpy.context.view_layer.update()
  poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
 if plan.get('stability_mode'):
  # Suppress frame-level retarget/foot-plant spikes while retaining the
  # low-frequency stride. Circular filtering also matches loop velocity.
  cyclic=row.get('cyclic',False);count=len(poses)-1 if cyclic else len(poses)
  values=[{n:m.decompose() for n,m in p.items()} for p in poses[:count]]
  for _ in range(plan.get('temporal_smoothing_passes',4)):
   filtered=[]
   for i in range(count):
    a=values[(i-1)%count if cyclic else max(0,i-1)];b=values[i];c=values[(i+1)%count if cyclic else min(count-1,i+1)];out={}
    for n in b:
     la,qa,sa=a[n];lb,qb,sb=b[n];lc,qc,sc=c[n]
     out[n]=((la+2*lb+lc)/4,qa.slerp(qb,2/3).slerp(qc,.25),(sa+2*sb+sc)/4)
    filtered.append(out)
   values=filtered
  if cyclic:values.append(values[0])
  rig.animation_data_clear();poses=[]
  spin_start=None
  for frame_index,frame in enumerate(values):
   for n,(l,q,s) in frame.items():
    p=rig.pose.bones[n];p.rotation_mode='QUATERNION';p.location=l;p.rotation_quaternion=q;p.scale=s
   bpy.context.view_layer.update()
   if row.get('source_policy')=='jump_burst':
    # The retargeted pelvis contains a near-instant orientation jump.
    # Keep the Tornado limb poses but give the body a continuous full turn,
    # authored on pelvis so gameplay root/camera motion remains unchanged.
    world_pose=rig_world@rig.pose.bones['pelvis'].matrix
    if spin_start is None:spin_start=world_pose.to_quaternion()
    phase=min(1.,frame_index/row['fps']/row['active_duration']);phase=phase*phase*(3-2*phase)
    rotation=Quaternion((0,0,1),2*math.pi*phase)@spin_start
    m=rotation.to_matrix().to_4x4();m.translation=world_pose.translation;rig.pose.bones['pelvis'].matrix=rig_world.inverted()@m;bpy.context.view_layer.update()
   pivot=rig.pose.bones['weaponPivot'].matrix.copy();pivot.translation=rig.pose.bones['spine_3'].matrix.translation;rig.pose.bones['weaponPivot'].matrix=pivot;bpy.context.view_layer.update()
   rig.pose.bones['weapon'].matrix=rig.pose.bones['attachHand_R'].matrix.copy();bpy.context.view_layer.update()
   goals={n:rig.pose.bones[e].matrix.copy() for n,e in {'leg_L_IKTARGET':'ankle_L','leg_R_IKTARGET':'ankle_R','weaponHand_L':'hand_L','weaponHand_R':'hand_R'}.items()}
   for n,m in goals.items():rig.pose.bones[n].matrix=m
   bpy.context.view_layer.update();poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
 action=bpy.data.actions.new(Path(row['dmx']).stem);rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=action
 previous={}
 for i,values in enumerate(poses):
  for n,m in values.items():
   p=rig.pose.bones[n];p.rotation_mode='QUATERNION'
   if plan.get('stability_mode'):
    l,q,s=m.decompose()
    if n in previous and previous[n].dot(q)<0:q.negate()
    previous[n]=q.copy();p.location=l;p.rotation_quaternion=q;p.scale=s
   else:p.matrix_basis=m
   for attr in ('location','rotation_quaternion','scale'):p.keyframe_insert(attr,frame=i,group=n)
 if plan.get('stability_mode'):
  for curve in action.layers[0].strips[0].channelbag(action.slots[0]).fcurves:
   for point in curve.keyframe_points:point.interpolation='LINEAR'
 scene.frame_start=0;scene.frame_end=row['frames']-1;scene.render.fps=round(row['fps']);scene.render.fps_base=round(row['fps'])/row['fps']
 rig.matrix_world=Matrix.Rotation(math.pi/2,4,'Z')@rig_world
 scene.vs.export_path=str(Path(plan['content'])/Path(row['dmx']).parent);scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc';scene.vs.model_scale=39.37007874015748;scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False;scene.vs.export_keyframe_scale=False
 rig.vs.subdir='.';rig.hide_set(False);rig.hide_viewport=False
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;scene.frame_set(0);bpy.context.view_layer.update();utils.State.update_scene(scene);utils.make_export_list(scene)
 assert bpy.ops.export_scene.smd()=={'FINISHED'}
 assert (Path(plan['content'])/row['dmx']).exists(),row
 report.append({'source_action':row['action'],'dmx':row['dmx'],'frames':row['frames'],'fps':row['fps'],'duration':row['duration']})
 print('EXPORTED',row['action'],row['frames'],'frames',flush=True)
report_path=ROOT/('reports/'+plan.get('build_tag','v9')+'_timed_exports.json')
if ('--only-idle' in sys.argv or '--only-jump' in sys.argv) and report_path.exists():
 old={r['dmx']:r for r in json.loads(report_path.read_text())};old.update({r['dmx']:r for r in report});report=list(old.values())
report_path.write_text(json.dumps(report,indent=2))
