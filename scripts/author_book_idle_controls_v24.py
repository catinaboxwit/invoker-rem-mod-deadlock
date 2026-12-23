"""Drive the opening only in the existing OOC transition/idle, with a low-LOD guide."""
import json,math,re
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,save
from v23_native import dm,R,channels,sample,set_layer,euler
plan=json.loads((ROOT/'config/runtime_v24_plan.json').read_text());CONTENT=Path(plan['content']);book=json.loads((ROOT/'config/v24_book_opening.json').read_text());wrist=json.loads((ROOT/'config/v24_upward_claw.json').read_text());survey=json.loads((ROOT/'reports/v24_guide_survey.json').read_text());assert survey['maximum_stock_angle_degrees']<135
reports=[]
for row in plan['clips']:
 root=ROOT/'assets/v24_reference/deadlock/models/heroes_wip/familiar/clips';doc=dm.load(str(root/(row['name']+'.dmx')));ch=channels(doc);orientation=ch[(plan['guide_bone'],'orientation')];position=ch[(plan['guide_bone'],'position')];layer=orientation['log']['layers'][0];values=[];angles=[]
 base=R.from_quat(sample(orientation,0))
 for time in layer['times']:
  t=float(time);progress=1. if row['name']=='out_of_combat_stand_idle' else np.clip((t-.5)/.6,0,1);angle=140.+35.*progress;direction=-sample(position,t);direction/=np.linalg.norm(direction);y=base.apply([0,1,0]);y-=direction*np.dot(y,direction);y/=np.linalg.norm(y);side=np.cross(y,direction)
  if np.dot(side,base.apply([0,0,1]))<0:y=-y;side=-side
  z=direction*math.cos(math.radians(angle))+side*math.sin(math.radians(angle));x=np.cross(y,z);q=R.from_matrix(np.column_stack([x,y,z])).as_quat()
  if values and np.dot(values[-1],q)<0:q=-q
  values.append(q);angles.append({'time':t,'angle':angle,'progress':float(progress)})
 set_layer(orientation,values);out=CONTENT/row['dmx'];out.parent.mkdir(parents=True,exist_ok=True);doc.write(str(out),'binary',9);template=parse_kv3((root/(row['name']+'.vnmclip')).read_text());template['m_sourceFilename']=row['dmx'];save(CONTENT/row['override'],template);reports.append({'clip':row['name'],'samples':angles})
old=json.loads((ROOT/'config/runtime_v23_plan.json').read_text());text=(Path(old['content'])/old['hero_model']).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children'];next(n for n in nodes if n['_class']=='RenderMeshList')['children'][-1]['filename']=plan['native_case_dmx'];constraints=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];constraint={'_class':'AnimConstraintOrient','name':'claw_palm_up24','children':[{'_class':'AnimConstraintSlave','parent_bone':'hand_R','weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'arm_lower_R','weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':euler(wrist['wrist_rotation_relative_forearm_xyzw'])}]};constraints.insert(len(constraints)-16,constraint)
drivers=[]
for i,name in enumerate(book['morphs']):
 n={'_class':'AnimConstraintDotToMorph','m_sBoneName':plan['guide_bone'],'m_sTargetBoneName':plan['guide_target'],'m_sMorphChannelName':name,'m_flRemap':[140.+35*i/8,140.+35*(i+1)/8,0.,1.]};drivers.append(n);constraints.append(n)
attachments=next(n for n in nodes if n['_class']=='AttachmentList')['children'];next(n for n in attachments if n['name']=='iv_orb_cluster22')['relative_origin']=wrist['orb_attachment_offset_source']
out=text.splitlines()[0]+'\n'+serialize(doc)+'\n';out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out);(CONTENT/plan['hero_model']).write_text(out)
(ROOT/'config/v24_idle_controls.json').write_text(json.dumps({'guide':'tail_8 to parent tail_7','guide_in_low_lod49':True,'default_stock_angle_maximum':survey['maximum_stock_angle_degrees'],'opening_angle_range':[140,175],'delay_seconds':.5,'opening_seconds':.6,'wrist_constraint':constraint,'morph_drivers':drivers,'clips':reports},indent=2));print('AUTHORED upward wrist, 0.5s delay / 0.6s opening and held-open idle')
