"""Aim the existing head joint at the compiled book center in the two idle clips."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1]
prefix=(ROOT/'scripts/review_book_flex_v25.py').read_text().split("suffix='checks=[]'")[0];exec(prefix,globals())
from v23_native import dm,channels,sample,set_layer
plan=json.loads((ROOT/'config/runtime_v26_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v25_plan.json').read_text());eye=Vector((.081,.085,0));forward=Vector((0,1,0));rows=[]
def center():
 ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();acc=Vector();area=0.
 for p in m.polygons:
  if book.material_slots[p.material_index].material.name!='invoker_kid_book':continue
  for i in range(1,len(p.vertices)-1):
   a,b,c=[ev.matrix_world@m.vertices[j].co for j in (p.vertices[0],p.vertices[i],p.vertices[i+1])];w=(b-a).cross(c-a).length/2;acc+=(a+b+c)*(w/3);area+=w
 ev.to_mesh_clear();return acc/area
for row,previous in zip(plan['clips'],old['clips']):
 source=dm.load(str(Path(old['content'])/previous['dmx']));ch=channels(source);orient=ch[('head','orientation')];times=[float(t) for t in orient['log']['layers'][0]['times']];values=[];records=[];rig.animation_data.action,rig.animation_data.action_slot=actions[row['name']]
 for t in times:
  scene.frame_set(round(t*30));apply();h=native_pose('head');parent=native_pose('neck_0');base=h.to_quaternion();local=parent.to_quaternion().inverted()@base;expected=sample(orient,t);axis_error=local.rotation_difference(Quaternion((expected[3],*expected[:3]))).angle;axis_error=min(axis_error,2*math.pi-axis_error);assert axis_error<.003,(row['name'],t,axis_error)
  target=center();goal=base.copy()
  for _ in range(6):
   eye_world=h.translation+goal@eye;direction=(target-eye_world).normalized();goal=(goal@forward).rotation_difference(direction)@goal
  delta=base.rotation_difference(goal).angle;delta=min(delta,2*math.pi-delta)
  u=1. if row['name']=='out_of_combat_stand_idle' else max(0.,min(1.,(t-.8)/.4));weight=u*u*(3-2*u);rotation=base.slerp(goal,weight);local=parent.to_quaternion().inverted()@rotation
  outq=[local.x,local.y,local.z,local.w]
  if values and sum(a*b for a,b in zip(values[-1],outq))<0:outq=[-v for v in outq]
  assert delta*weight<math.radians(75),(row['name'],t,math.degrees(delta)*weight)
  values.append(outq);aim=(target-(h.translation+rotation@eye)).normalized();error=math.degrees((rotation@forward).angle(aim));records.append({'time':t,'blend':weight,'book_center_world_m':list(target),'head_turn_degrees':math.degrees(delta)*weight,'gaze_error_degrees':error})
 set_layer(orient,values);out=Path(plan['content'])/row['dmx'];out.parent.mkdir(parents=True,exist_ok=True);source.write(str(out),'binary',9);rows.append({'clip':row['name'],'samples':records})
report={'eye_origin_head_local_m':list(eye),'eye_origin_is_geometric_approximation':True,'head_forward_local':list(forward),'turn_in_seconds':[.8,1.2],'only_head_orientation_changed_from_test25':True,'clips':rows};(ROOT/'config/v26_book_gaze.json').write_text(json.dumps(report,indent=2));print('AUTHORED book-center head gaze',[(r['clip'],max(s['head_turn_degrees'] for s in r['samples'])) for r in rows],flush=True)
