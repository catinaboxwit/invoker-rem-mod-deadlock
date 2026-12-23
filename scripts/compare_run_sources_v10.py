import bpy,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];rig=bpy.data.objects['Rem_Rig'];scene=bpy.context.scene
for o in scene.objects:
 if o.type=='MESH':o.hide_viewport=True
current=bpy.data.actions['Invoker_Run_01']
with bpy.data.libraries.load(str(ROOT/'assets/rigged/invoker_runtime_v5.blend'),link=False) as (src,dst):dst.actions=['Invoker_Run_01']
old=dst.actions[0];report=[]
for label,a in [('v6_planted',current),('v5_original',old)]:
 rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0];first,last=a.frame_range;pos=[];rot=[]
 for i in range(round(last-first)+1):
  scene.frame_set(int(first)+i);bpy.context.view_layer.update();pos.append({n:(rig.matrix_world@rig.pose.bones[n].matrix).translation.copy() for n in ('ankle_L','ankle_R')});rot.append({n:(rig.matrix_world@rig.pose.bones[n].matrix).to_quaternion() for n in ('ankle_L','ankle_R')})
 report.append({'source':label,'frames':len(pos),'maximum_native_step_m':{n:max((x[n]-y[n]).length for x,y in zip(pos,pos[1:])) for n in pos[0]},'maximum_native_angular_step_rad':{n:max(2*math.acos(min(1,abs(x[n].dot(y[n])))) for x,y in zip(rot,rot[1:])) for n in rot[0]}})
(ROOT/'reports/v10_run_source_comparison.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
