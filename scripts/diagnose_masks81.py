"""Audit broad phase participation and initial contacts using compiled guard frames."""
import json,collections
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from fit_layer_order79 import source_layers
from v23_native import dm
from pathlib import Path

def repaired_masks(fe):
 old=json.loads((ROOT/'reports/v75_physics.json').read_text())['m_pFeModel'];s=old['m_nStaticNodes'];original=dict(zip(old['m_CtrlName'][s:old['m_nNodeCount']],old['m_TreeCollisionMasks']));out=[]
 for index,name in enumerate(fe['m_CtrlName'][fe['m_nStaticNodes']:fe['m_nNodeCount']],fe['m_nStaticNodes']):
  if index>=fe['m_nFirstPositionDrivenNode']:value=0
  elif name.startswith('$cloth_m0p'):value=8|64|128
  elif name.startswith('$cloth_m1p'):value=(32 if 10<=int(name.split('p')[-1])<=25 else 16)|64
  else:value=original[name]&15
  out.append(value)
 leaves=len(out)
 for i,row in enumerate(fe['m_TreeChildren']):
  assert max(row['nChild'])<leaves+i
  out.append(out[row['nChild'][0]]|out[row['nChild'][1]])
 return out

def contacts(fe,masks):
 static=fe['m_nStaticNodes'];frames=[]
 for pose in fe['m_InitPose']:
  m=np.eye(4);m[:3,3]=pose[:3];m[:3,:3]=Rotation.from_quat(pose[4:]).as_matrix();frames.append(m)
 hits=[]
 for i,name in enumerate(fe['m_CtrlName'][static:fe['m_nNodeCount']],static):
  p=np.array(fe['m_InitPose'][i][:3]);mask=masks[i-static];radius=fe['m_NodeCollisionRadii'][i-static]
  for k,c in enumerate(fe['m_TaperedCapsuleRigids']):
   if not mask&c['nCollisionMask']:continue
   a,b=np.array(c['vSphere']);point=(np.linalg.inv(frames[c['nNode']])@np.r_[p,1])[:3];edge=b[:3]-a[:3];t=np.clip((point-a[:3])@edge/max(edge@edge,1e-12),0,1);gap=np.linalg.norm(point-(a[:3]+t*edge))-(a[3]*(1-t)+b[3]*t)-radius
   if gap<-.001:hits.append({'node':name,'type':'capsule','guard':k,'mask':c['nCollisionMask'],'penetration_cm':float(-gap*2.54)})
  for k,c in enumerate(fe['m_BoxRigids']):
   if not mask&c['nCollisionMask']:continue
   local=np.eye(4);local[:3,3]=c['tmFrame2'][:3];local[:3,:3]=Rotation.from_quat(c['tmFrame2'][4:]).as_matrix();point=(np.linalg.inv(frames[c['nNode']]@local)@np.r_[p,1])[:3];delta=abs(point)-c['vSize'];gap=np.linalg.norm(np.maximum(delta,0))+min(float(delta.max()),0)-radius
   if gap<-.001:hits.append({'node':name,'type':'box','guard':k,'mask':c['nCollisionMask'],'penetration_cm':float(-gap*2.54)})
 return hits

if __name__=='__main__':
 f=json.loads((ROOT/'reports/v80_physics.json').read_text())['m_pFeModel'];new=repaired_masks(f);before=contacts(f,f['m_TreeCollisionMasks']);after=contacts(f,new);static=f['m_nStaticNodes'];rows=[{'node':n,'before':a,'after':b} for n,a,b in zip(f['m_CtrlName'][static:f['m_nNodeCount']],f['m_TreeCollisionMasks'],new)];p=json.loads((ROOT/'config/runtime_v80_plan.json').read_text());d=dm.load(str(Path(p['content'])/p['hero_dmx']));mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='PersonaCape60_Main');s=mesh['currentState'];pi=np.array(s['position$0Indices']);tri=pi[np.array([i for fs in mesh['faceSets'] for i in fs['faces'] if i>=0]).reshape(-1,3)];pos=np.array(s['position$0']);area=np.linalg.norm(np.cross(pos[tri[:,1]]-pos[tri[:,0]],pos[tri[:,2]]-pos[tri[:,0]]),axis=1);assert (area>1e-8).all()
 final=ROOT/'reports/v81_physics.json'
 if final.exists():
  repaired=json.loads(final.read_text())['m_pFeModel'];after=contacts(repaired,repaired['m_TreeCollisionMasks'])
 out=ROOT/'reports/build81';out.mkdir(exist_ok=True);report={'mask_changes':rows,'initial_contacts_before':before,'initial_contacts_after':after,'after_includes_floor_and_guard_repairs':final.exists(),'long_triangles':len(tri),'long_degenerate_triangles':0,'long_uv_topology_reused':True,'native_simulation_run':False};(out/'diagnosis.json').write_text(json.dumps(report,indent=2));print('contacts before/after',len(before),len(after));print('after',json.dumps(after)[:5000]);print('group changes',collections.Counter((r['before'],r['after']) for r in rows))
