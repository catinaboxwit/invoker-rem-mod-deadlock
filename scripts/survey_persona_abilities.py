import bpy,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/ability_reference/persona.gltf'))
rig=next(o for o in bpy.context.selected_objects if o.type=='ARMATURE')
actions=[(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips]
rig.animation_data_clear();rig.animation_data_create()
rows=[]
for action,slot in actions:
 rig.animation_data.action=action;rig.animation_data.action_slot=slot
 first,last=map(round,action.frame_range)
 yaws=[];heights=[]
 for frame in range(first,last+1):
  bpy.context.scene.frame_set(frame)
  matrix=rig.matrix_world@rig.pose.bones['pelvis'].matrix
  forward=matrix.to_3x3()@__import__('mathutils').Vector((0,1,0))
  yaw=math.atan2(forward.y,forward.x)
  if yaws:
   while yaw-yaws[-1]>math.pi:yaw-=math.tau
   while yaw-yaws[-1]<-math.pi:yaw+=math.tau
  yaws.append(yaw);heights.append(matrix.translation.z)
 rows.append({'name':action.name,'frames':last-first+1,'turn_degrees':math.degrees(max(yaws)-min(yaws)),'height_range':max(heights)-min(heights)})
(ROOT/'reports/persona_ability_survey.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2),flush=True)
