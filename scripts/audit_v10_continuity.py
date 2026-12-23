"""Measure playback between native keys and during direction blends."""
import bpy,json,math,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];bones=['ankle_L','ankle_R','hand_R','head','spine_3'];scene=bpy.context.scene
def angle(a,b):return 2*math.acos(min(1.,abs(a.normalized().dot(b.normalized()))))
def inspect(tag):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for action in list(bpy.data.actions):bpy.data.actions.remove(action)
 p=ROOT/f'assets/compiled_review/{tag}_persona_motion.gltf';d=json.loads(p.read_text())
 # The clip decoder may choose q or -q at each key (identical rotations).
 # glTF specifies shortest-arc quaternion interpolation, while Blender's
 # four imported component curves can cross zero for opposite signs.
 # Normalize review-only quaternion signs without changing any keyed pose.
 buffers=[bytearray((p.parent/b['uri']).read_bytes()) for b in d['buffers']]
 for anim in d['animations']:
  for channel in anim['channels']:
   if channel['target']['path']!='rotation':continue
   accessor=d['accessors'][anim['samplers'][channel['sampler']]['output']]
   if accessor['count']<2:continue
   assert accessor['componentType']==5126 and accessor['type']=='VEC4'
   view=d['bufferViews'][accessor['bufferView']];data=buffers[view['buffer']];start=view.get('byteOffset',0)+accessor.get('byteOffset',0);stride=view.get('byteStride',16);previous=None
   for i in range(accessor['count']):
    offset=start+i*stride;q=struct.unpack_from('<4f',data,offset)
    if previous and sum(a*b for a,b in zip(previous,q))<0:q=tuple(-v for v in q);struct.pack_into('<4f',data,offset,*q)
    previous=q
 for i,data in enumerate(buffers):
  name=f'{tag}_continuity_buffer_{i}.bin';(p.parent/name).write_bytes(data);d['buffers'][i]['uri']=name
 for a in d['animations']:a['name']=a['name'].replace('\\','/').split('/')[-1]
 short=p.with_name(tag+'_continuity.gltf');short.write_text(json.dumps(d));bpy.ops.import_scene.gltf(filepath=str(short))
 rig=next(o for o in scene.objects if o.type=='ARMATURE')
 for o in scene.objects:
  if o.type=='MESH':o.hide_viewport=True
 actions={s.action.name:(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips};result={};traces={}
 for name in ('weapon_run_n','weapon_run_e','weapon_run_w','weapon_stand_idle','double_jump'):
  action,slot=actions[name];rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=slot
  first,last=action.frame_range;duration=(last-first)/scene.render.fps*scene.render.fps_base;n=max(2,round(duration*60));points=[];quats=[]
  for i in range(n+1):
   f=first+(last-first)*i/n;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
   points.append({b:(rig.matrix_world@rig.pose.bones[b].matrix).translation.copy() for b in bones});quats.append({b:(rig.matrix_world@rig.pose.bones[b].matrix).to_quaternion() for b in bones})
  result[name]={'duration_s':duration,'sample_rate_hz':n/duration,'maximum_step_m':{b:max((x[b]-y[b]).length for x,y in zip(points,points[1:])) for b in bones},'maximum_step_radians':{b:max(angle(x[b],y[b]) for x,y in zip(quats,quats[1:])) for b in bones},'loop_seam_m':{b:(points[-1][b]-points[0][b]).length for b in bones},'loop_seam_radians':{b:angle(quats[-1][b],quats[0][b]) for b in bones}}
  traces[name]=points
 if all(len(traces[n])==len(traces['weapon_run_n']) for n in ('weapon_run_e','weapon_run_w')):
  result['direction_pose_disagreement_m']=max((x[b]-y[b]).length for n in ('weapon_run_e','weapon_run_w') for x,y in zip(traces['weapon_run_n'],traces[n]) for b in bones)
 return result
old=inspect('v9');new=inspect('v10')
(ROOT/'reports/v10_continuity_measurements.json').write_text(json.dumps({'v9':old,'v10':new},indent=2))
# A loop must not teleport at wrap; directional blends use the same stride.
assert new['direction_pose_disagreement_m']<.002,new['direction_pose_disagreement_m']
for name in ('weapon_run_n','weapon_run_e','weapon_run_w','weapon_stand_idle'):
 assert max(new[name]['loop_seam_m'].values())<.003,(name,new[name])
 assert max(new[name]['loop_seam_radians'].values())<.02,(name,new[name])
 assert max(new[name]['maximum_step_radians'].values())<.7,(name,new[name])
 assert max(new[name]['maximum_step_m'].values())<.15,(name,new[name])
assert max(new['double_jump']['maximum_step_radians'].values())<.7,new['double_jump']
out={'passed':True,'comparison':'Compiled v9 versus v10 sampled at approximately 60 Hz, including intervals between native keys. Does not execute the live graph or physics.','v9':old,'v10':new}
(ROOT/'reports/v10_continuity_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
