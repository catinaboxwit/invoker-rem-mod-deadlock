"""Aim measured paired eye normals at the page center, retaining native timing."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix,Quaternion
ROOT=Path(__file__).resolve().parents[1];exec((ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0].replace('v27_','v28_'),globals())
from v23_native import dm,channels,sample,set_layer
from runtime_common import save
p=json.loads((ROOT/'config/runtime_v29_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v28_plan.json').read_text());baseline=json.loads((ROOT/'config/runtime_v25_plan.json').read_text());eye=json.loads((ROOT/'config/v29_eye_frame.json').read_text());eye_local=Vector(eye['eye_center_head_local_m']);forward=Vector(eye['forward_head_local']);face=Matrix(tuple(Vector(eye[k]) for k in ('up_head_local','forward_head_local','right_head_local'))).transposed();assert abs(face.determinant()-1)<1e-4
def center():
 ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();total=Vector();area=0.
 for poly in m.polygons:
  if book.material_slots[poly.material_index].material.name!='invoker_kid_book':continue
  for i in range(1,len(poly.vertices)-1):
   a,b,c=[ev.matrix_world@m.vertices[j].co for j in (poly.vertices[0],poly.vertices[i],poly.vertices[i+1])];w=(b-a).cross(c-a).length/2;total+=(a+b+c)*(w/3);area+=w
 ev.to_mesh_clear();return total/area
rows=[]
for row,oldrow,baserow in zip(p['clips'],old['clips'],baseline['clips']):
 source=dm.load(str(Path(old['content'])/oldrow['dmx']));sc=channels(source);bc=channels(dm.load(str(Path(baseline['content'])/baserow['dmx'])));track=sc[('head','orientation')];times=[float(t) for t in track['log']['layers'][0]['times']];values=[];records=[];rig.animation_data.action,rig.animation_data.action_slot=actions[row['name']]
 for t in times:
  scene.frame_set(round(t*30));apply();h=native_pose('head');neck=native_pose('neck_0');v=sample(bc[('head','orientation')],t);base=neck.to_quaternion()@Quaternion((v[3],*v[:3]));target=center();goal=base.copy()
  for _ in range(12):
   direction=(target-(h.translation+goal@eye_local)).normalized();right=Vector((0,0,1)).cross(direction).normalized();up=direction.cross(right).normalized();goal=(Matrix((up,direction,right)).transposed()@face.inverted()).to_quaternion()
  u=1. if row['name']=='out_of_combat_stand_idle' else max(0.,min(1.,(t-.8)/.4));u=u*u*(3-2*u);rot=base.slerp(goal,u);local=neck.to_quaternion().inverted()@rot;value=[local.x,local.y,local.z,local.w]
  if values and np.dot(values[-1],value)<0:value=[-v for v in value]
  values.append(value);f=rot@forward;error=math.degrees(f.angle((target-(h.translation+rot@eye_local)).normalized()));bonef=rot@Vector((0,1,0));oldf=h.to_quaternion()@Vector((0,1,0));records.append({'time':t,'blend':u,'eye_aim_error_degrees':error,'head_downward_pitch_degrees':math.degrees(math.atan2(-bonef.z,math.hypot(bonef.x,bonef.y))),'test28_head_downward_pitch_degrees':math.degrees(math.atan2(-oldf.z,math.hypot(oldf.x,oldf.y))),'book_center_world_m':list(target)})
 set_layer(track,values);path=Path(p['content'])/row['dmx'];path.parent.mkdir(parents=True,exist_ok=True);source.write(str(path),'binary',9);clip=parse_kv3((Path(p['content'])/row['override']).read_text());clip['m_sourceFilename']=row['dmx'];save(Path(p['content'])/row['override'],clip);rows.append({'clip':row['name'],'samples':records})
assert max(s['eye_aim_error_degrees'] for r in rows for s in r['samples'] if s['blend']==1)<.1
(ROOT/'config/v29_reading_pose.json').write_text(json.dumps({'eye_frame':eye,'head_turn_seconds':[.8,1.2],'book_lift_preserved_from_test28':True,'clips':rows},indent=2));print('AUTHORED measured eye gaze',flush=True)
