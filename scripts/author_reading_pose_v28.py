"""Lift the open book and author a shallower upright gaze at the raised center."""
import bpy,json,math,sys,re
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix,Quaternion
ROOT=Path(__file__).resolve().parents[1];exec((ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0],globals())
from v23_native import dm,channels,sample,set_layer
from runtime_common import serialize,save
plan=json.loads((ROOT/'config/runtime_v28_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v27_plan.json').read_text());native=json.loads((ROOT/'config/runtime_v25_plan.json').read_text());eye_local=Vector((.081,.085,0));forward=Vector((0,1,0));rise=.18;pitch_limit=20.
rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle'];scene.frame_set(0);apply();parent=native_pose('pillow_1');lift_local=parent.to_quaternion().inverted()@Vector((0,0,rise));original=samples.copy()
for k,row in enumerate(controller['m_inputList']):
 u=max(0.,min(1.,(row['m_inputValue'][2]-40)/8));u=u*u*(3-2*u)
 for value in row['m_outputTransformList']:
  for axis in range(3):value[axis]+=lift_local[axis]/.0254*u
samples[:]=np.array([r['m_outputTransformList'] for r in controller['m_inputList']]);text=(Path(plan['content'])/plan['hero_model']).read_text();doc=parse_kv3(text);node=next(c for c in next(n for n in doc['rootNode']['children'] if n['_class']=='AnimConstraintList')['children'] if c.get('m_name')=='persona_book_skeletal_open27');node['m_inputList']=controller['m_inputList'];out=text.splitlines()[0]+'\n'+serialize(doc)+'\n';out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out);(Path(plan['content'])/plan['hero_model']).write_text(out)
spec28=json.loads((ROOT/'config/v27_skeletal_book.json').read_text());spec28['constraint']=node;spec28['frames']=[r['m_outputTransformList'] for r in controller['m_inputList'][2:]];spec28['book_lift_world_m']=rise;(ROOT/'config/v28_skeletal_book.json').write_text(json.dumps(spec28,indent=2))
def center():
 ev=book.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();total=Vector();area=0.
 for poly in m.polygons:
  if book.material_slots[poly.material_index].material.name!='invoker_kid_book':continue
  for i in range(1,len(poly.vertices)-1):
   a,b,c=[ev.matrix_world@m.vertices[j].co for j in (poly.vertices[0],poly.vertices[i],poly.vertices[i+1])];w=(b-a).cross(c-a).length/2;total+=(a+b+c)*(w/3);area+=w
 ev.to_mesh_clear();return total/area
rows=[]
for row,prior,base_row in zip(plan['clips'],old['clips'],native['clips']):
 source=dm.load(str(Path(old['content'])/prior['dmx']));sc=channels(source);baseline=channels(dm.load(str(Path(native['content'])/base_row['dmx'])));head=sc[('head','orientation')];times=[float(t) for t in head['log']['layers'][0]['times']];values=[];records=[];rig.animation_data.action,rig.animation_data.action_slot=actions[row['name']]
 for t in times:
  scene.frame_set(round(t*30));apply();h=native_pose('head');neck=native_pose('neck_0');v=sample(baseline[('head','orientation')],t);base=neck.to_quaternion()@Quaternion((v[3],*v[:3]));target=center();goal=base.copy()
  for _ in range(6):
   direction=(target-(h.translation+goal@eye_local)).normalized();horizontal=Vector((direction.x,direction.y,0)).normalized();declination=math.atan2(-direction.z,math.hypot(direction.x,direction.y));declination=min(math.radians(pitch_limit),declination);look=horizontal*math.cos(declination)+Vector((0,0,-math.sin(declination)));right=Vector((0,0,1)).cross(look).normalized();up=look.cross(right).normalized();goal=Matrix((up,look,right)).transposed().to_quaternion()
  u=1. if row['name']=='out_of_combat_stand_idle' else max(0.,min(1.,(t-.8)/.4));u=u*u*(3-2*u);rot=base.slerp(goal,u);local=neck.to_quaternion().inverted()@rot;value=[local.x,local.y,local.z,local.w]
  if values and np.dot(values[-1],value)<0:value=[-v for v in value]
  values.append(value);f=rot@forward;pitch=math.degrees(math.atan2(-f.z,math.hypot(f.x,f.y)));records.append({'time':t,'blend':u,'head_downward_pitch_degrees':pitch,'book_center_world_m':list(target)})
 set_layer(head,values);target_file=Path(plan['content'])/row['dmx'];target_file.parent.mkdir(parents=True,exist_ok=True);source.write(str(target_file),'binary',9);clip=parse_kv3((Path(plan['content'])/row['override']).read_text());clip['m_sourceFilename']=row['dmx'];save(Path(plan['content'])/row['override'],clip);rows.append({'clip':row['name'],'samples':records})
(ROOT/'config/v28_reading_pose.json').write_text(json.dumps({'book_lift_world_m':rise,'book_lift_pillow_local_m':list(lift_local),'head_maximum_downward_pitch_degrees':pitch_limit,'head_roll_upright':True,'head_turn_seconds':[.8,1.2],'eye_origin_head_local_m':list(eye_local),'clips':rows},indent=2));print('AUTHORED book lift',rise,'m; head downward pitch capped at',pitch_limit,'degrees',flush=True)
