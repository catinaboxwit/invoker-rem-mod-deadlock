"""Isolate test.28 and shrink/anchor only the muzzle family for test.29."""
import json,shutil,re
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
old=json.loads((ROOT/'config/runtime_v28_plan.json').read_text());p=json.loads(json.dumps(old));p['version']='0.1.0-runtime-test.29-hand-gaze-audio';p['base']='staging/v28_compiled'
for k in ('content','game'):p[k]=p[k].replace('invoker_rem_book28','invoker_rem_book29');shutil.copytree(old[k],p[k],dirs_exist_ok=True)
for row in p['clips']:row['dmx']='models/invoker_rem/book29/'+row['name']+'.dmx'
p['particle_sources']=[n for n in old['particle_sources'] if '_muzzle.vpcf' in n];p['audio_targets']=['sounds/weapons/familiar/familiar_wpn_fire_%02d.vsnd_c'%i for i in range(1,7)]+['sounds/weapons/familiar/familiar_wpn_last_shot_01.vsnd_c']
def write(path,d,header):
 text=serialize(d);text=re.sub(r'"((?:materials|particles)/[^"\n]+\.(?:vtex|vpcf))"',r'resource:"\1"',text);text=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',text);path.write_text(header+'\n'+text+'\n')
changes=[]
for name in p['particle_sources']:
 path=Path(p['content'])/name;text=path.read_text();d=parse_kv3(text);d['m_flConstantRadius']=d.get('m_flConstantRadius',5)*.25
 for v in d.get('m_Initializers',[]):
  cls=v['_class']
  if cls=='C_INIT_InitFloat' and v.get('m_nOutputField',3)==3:
   for k in ('m_flRandomMin','m_flRandomMax','m_flLiteralValue'):
    if k in v['m_InputValue']:v['m_InputValue'][k]*=.25
  if cls=='C_INIT_CreationNoise' and v.get('m_nFieldOutput',3)==3:
   for k in ('m_flOutputMin','m_flOutputMax'):
    if k in v:v[k]*=.25
  if cls=='C_INIT_CreateWithinSphere':
   for k in ('m_fRadiusMin','m_fRadiusMax','m_fSpeedMin','m_fSpeedMax'):
    if k in v:v[k]*=.25
   for k in ('m_LocalCoordinateSystemSpeedMin','m_LocalCoordinateSystemSpeedMax'):
    if k in v:v[k]=[x*.25 for x in v[k]]
  if cls=='C_INIT_InitialVelocityNoise':
   for k in ('m_vecOutputMin','m_vecOutputMax'):
    if k in v:v[k]=[x*.25 for x in v[k]]
 # The actual illumination and bloom stay at the hand; no launch velocity/jitter.
 if any(s in name for s in ('_flash_','_bloom_')):
  for v in d.get('m_Initializers',[]):
   if v['_class']=='C_INIT_CreateWithinSphere':
    v.update(m_fRadiusMin=0.,m_fRadiusMax=0.,m_fSpeedMin=0.,m_fSpeedMax=0.,m_LocalCoordinateSystemSpeedMin=[0.,0.,0.],m_LocalCoordinateSystemSpeedMax=[0.,0.,0.],m_nControlPointNumber=0)
  d['m_Operators']=[v for v in d.get('m_Operators',[]) if not(v['_class']=='C_OP_VectorNoise' and v.get('m_nFieldOutput',0)==0)]
  lock=next(v for v in d['m_Operators'] if v['_class']=='C_OP_PositionLock');lock.update(m_nControlPointNumber=0,m_flStartTime_min=0.,m_flStartTime_max=0.,m_flEndTime_min=1.,m_flEndTime_max=1.)
 write(path,d,text.splitlines()[0]);changes.append(name)
path=Path(p['content'])/p['hero_model'];text=path.read_text();d=parse_kv3(text);refs=json.loads((ROOT/'config/v23_persona_reference.json').read_text())['finger_positions_relative_hand_source'];base=np.mean([v for n,v in refs.items() if '_0_R' in n and 'thumb' not in n],axis=0);palm=base*.58+np.array([-.0316144,-.9863626,.1615226])*.2
attachments=[]
for n in walk(d):
 if n.get('_class')=='Attachment' and n.get('name')=='muzzle_fx':
  before=dict(n);n.update(parent_bone='hand_R',relative_origin=palm.tolist(),relative_angles=[0.,0.,0.]);attachments.append({'before':before,'after':dict(n)})
assert len(attachments)==1;write(path,d,text.splitlines()[0]);shutil.copy2(ROOT/'config/v28_skeletal_book.json',ROOT/'config/v29_skeletal_book.json');(ROOT/'config/runtime_v29_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v29_muzzle.json').write_text(json.dumps({'radius_multiplier':.25,'center_on_casting_palm':True,'attachments':attachments,'particles':changes,'travel_and_impact_unchanged':True},indent=2));print('PREPARED test29',len(changes),'muzzle particles; palm',palm.tolist())
