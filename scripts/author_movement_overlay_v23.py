"""Compose Persona torso/right-arm motion into native stock locomotion DMXs.

Keep stock timing, root, leg channels and left-hand IK goals. Bake right-hand
targets after the overlay so gameplay IK does not erase the custom gesture.
"""
import json,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Slerp
from runtime_common import ROOT,parse_kv3,save
from v23_native import dm,R,hierarchy,worlds,transform,channels,sample,set_layer
plan=json.loads((ROOT/'config/runtime_v23_plan.json').read_text());ref=json.loads((ROOT/'config/v23_persona_reference.json').read_text());CONTENT=Path(plan['content']);sourcebody=dm.load(str(CONTENT/plan['hero_source_before']));j,p=hierarchy(next(e for e in sourcebody.elements if e.type=='DmeModel'));bind=worlds(j,p)
names=ref['movement_bones'];curves={};identity=R.identity()
for name in names:
 values=R.from_quat([row[name] for row in ref['movement_deltas_display']]);correction=values[-1].inv()*values[0]
 corrected=R.from_quat([(q*Slerp([0,1],R.concatenate([identity,correction]))([i/32])[0]).as_quat() for i,q in enumerate(values)])
 # Circular binomial filtering suppresses source-key noise without changing
 # the stock locomotion clock or root/feet. One coherent overlay for all directions.
 loop=corrected[:-1]
 for unused in range(3):loop=R.from_quat([Slerp([0,1],R.concatenate([Slerp([0,1],R.concatenate([loop[(i-1)%32],loop[i]]))([2/3])[0],loop[(i+1)%32]]))([.25])[0].as_quat() for i in range(32)])
 fixed=R.from_matrix(np.array(ref['display_bind_world_native'][name])[:3,:3]).inv()*R.from_matrix(bind[name][:3,:3]);strength=.55 if name.startswith(('arm_','hand_','clavicle_')) else .60
 native=[fixed.inv()*Slerp([0,1],R.concatenate([identity,q]))([strength])[0]*fixed for q in loop];native.append(native[0]);curves[name]=Slerp(np.linspace(0,1,33),R.concatenate(native))
reports=[]
for row in plan['clips']:
 stem=row['name'];doc=dm.load(str(ROOT/f'assets/rem/v9_clip_templates/{stem}.dmx'));model=next(e for e in doc.elements if e.type=='DmeModel');joints,parents=hierarchy(model);chs=channels(doc);clip=next(e for e in doc.elements if e.type=='DmeChannelsClip');duration=round(float(clip['timeFrame']['duration']),3);assert duration==.6
 alltimes=sorted({float(t) for name in names+['weaponPivot','weapon','weaponHand_R'] for attr in ('position','orientation') for t in chs[(name,attr)]['log']['layers'][0]['times']});cache={};peak={n:0. for n in names};errors=[]
 for t in alltimes:
  local={n:transform(joint['transform']) for n,joint in joints.items()}
  for (name,attr),ch in chs.items():
   if name not in local:continue
   if attr=='position':local[name][:3,3]=sample(ch,t)
   elif attr=='orientation':local[name][:3,:3]=R.from_quat(sample(ch,t)).as_matrix()
  stock=worlds(joints,parents,local)
  phase=(t/duration)%1 if t<0 or t>duration else t/duration
  for name in names:
   delta=curves[name]([phase])[0];peak[name]=max(peak[name],delta.magnitude());local[name][:3,:3]=(R.from_matrix(local[name][:3,:3])*delta).as_matrix()
  current=worlds(joints,parents,local)
  # Rem resolves these weapon follow relationships before solving arm IK.
  pivot=current['weaponPivot'].copy();pivot[:3,3]=current['spine_3'][:3,3];local['weaponPivot']=np.linalg.inv(current[parents['weaponPivot']])@pivot if 'weaponPivot' in parents else pivot
  current=worlds(joints,parents,local);local['weapon']=np.linalg.inv(current[parents['weapon']])@current['attachHand_R'];current=worlds(joints,parents,local)
  local['weaponHand_R']=np.linalg.inv(current[parents['weaponHand_R']])@current['hand_R'];current=worlds(joints,parents,local)
  errors.append(float(np.linalg.norm(current['weaponHand_R'][:3,3]-current['hand_R'][:3,3])));cache[t]=local
 changed={}
 for name in names+['weaponPivot','weapon','weaponHand_R']:
  for attr in (['orientation'] if name in names else ['position','orientation']):
   ch=chs[(name,attr)];times=[float(t) for t in ch['log']['layers'][0]['times']];values=[R.from_matrix(cache[t][name][:3,:3]).as_quat() if attr=='orientation' else cache[t][name][:3,3] for t in times]
   if attr=='orientation':
    for i in range(1,len(values)):
     if np.dot(values[i-1],values[i])<0:values[i]=-values[i]
   set_layer(ch,values);changed[name+':'+attr]=True
 target=CONTENT/row['dmx'];target.parent.mkdir(parents=True,exist_ok=True);doc.write(str(target),'binary',9)
 template=parse_kv3((ROOT/f'assets/rem/v9_clip_templates/{stem}.vnmclip').read_text());template['m_sourceFilename']=row['dmx'];save(CONTENT/row['override'],template)
 reports.append({'clip':stem,'duration':duration,'frames':19,'changed_channels':sorted(changed),'maximum_hand_goal_error_source':max(errors),'overlay_peak_degrees':{n:math.degrees(v) for n,v in peak.items()}})
(ROOT/'reports/v23_movement_authoring.json').write_text(json.dumps({'source':'Original Persona run_anim, one 32-frame upper-body cycle, closed and circularly filtered.','run_variant':1,'torso_strength':.6,'right_arm_strength':.55,'stock_footwork_root_timing_and_events_preserved':True,'clips':reports},indent=2));print('AUTHORED',len(reports),'native stock gait clips with Persona upper-body motion')
