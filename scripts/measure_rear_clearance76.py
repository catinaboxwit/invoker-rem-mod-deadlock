"""Rear torso depth sampling in a spine-aligned frame; no cloth simulation."""
import json
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from cape_support75 import constrained_worlds

def rear_depth(triangles,points):
 uv=triangles[:,:,1:];v0=uv[:,1]-uv[:,0];v1=uv[:,2]-uv[:,0];det=v0[:,0]*v1[:,1]-v0[:,1]*v1[:,0];valid=abs(det)>1e-12;det=np.where(valid,det,1);result=[]
 for chunk in np.array_split(points,max(1,int(np.ceil(len(points)/96)))):
  q=chunk[:,None,1:]-uv[None,:,0];u=(q[:,:,0]*v1[None,:,1]-q[:,:,1]*v1[None,:,0])/det;v=(v0[None,:,0]*q[:,:,1]-v0[None,:,1]*q[:,:,0])/det;inside=valid[None,:]&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001);xx=triangles[None,:,0,0]+u*(triangles[None,:,1,0]-triangles[None,:,0,0])+v*(triangles[None,:,2,0]-triangles[None,:,0,0]);result.extend(np.min(np.where(inside,xx,np.inf),axis=1))
 return np.array(result)

def prepare(build):
 g=Gltf(ROOT/f'assets/compiled_review/v{build}_garments.gltf');body=next(x for x in g.primitives if x['material']=='invoker_kid_body' and len(x['positions'])>2000);cape=next(x for x in g.primitives if x['material']=='persona_cape60');sk=json.loads((ROOT/f'reports/v{build}_model.json').read_text())['m_modelSkeleton'];frame=bind_world(sk)[sk['m_boneName'].index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);torso=np.array([g.nodes[j]['name'] in ('pelvis','spine_0','spine_1','spine_2','spine_3','neck_0') for j in body['joints']]);weight=(torso[body['ids']]*body['weights']).sum(1);bodyfaces=body['faces'][(weight[body['faces']]>.8).all(1)]
 parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts'];manifest=json.loads((ROOT/f'assets/compiled_review/v{build}_cape_editor.json').read_text());regions={k:np.array(manifest['parts'][k]['triangle_indices']) for k in ('short','long')};og=Gltf(ROOT/'reports/cape_transfer/dota_shoulder.gltf').primitives[0];distance,ix=cKDTree(og['uv']).query(cape['uv']);mask=(distance<.001)&np.isin(ix,[i for c in parts['dota_shoulder']['components'] if c['component'] in (4,8,9) for i in c['ids']]);regions['ribbon']=np.flatnonzero(mask[cape['faces']].all(1));return g,body,cape,bodyfaces,regions,frame

def measure(build,clips):
 g,body,cape,bodyfaces,regions,frame=prepare(build);records=[];spine=g.names['spine_3'];rest=g.rest[spine]
 for clip,time in clips:
  world=constrained_worlds(g,clip,time);alignment=frame@rest@np.linalg.inv(world[spine]);bb=(alignment@np.c_[g.pose(body,world),np.ones(len(body['positions']))].T).T[:,:3];cc=(alignment@np.c_[g.pose(cape,world),np.ones(len(cape['positions']))].T).T[:,:3]
  for name,ids in regions.items():
   faces=cape['faces'][ids];samples=np.r_[cc[np.unique(faces)],cc[faces].mean(1)];depth=rear_depth(bb[bodyfaces],samples);hit=np.isfinite(depth);gap=depth[hit]-samples[hit,0];records.append({'clip':clip,'time':time,'part':name,'covered_samples':int(hit.sum()),'shirt_in_front_samples':int((gap<0).sum()),'minimum_clearance_cm':float(gap.min()*100) if hit.any() else None,'clearance_percentiles_cm':(np.quantile(gap,[0,.05,.5,.95])*100).tolist() if hit.any() else []})
 return records
if __name__=='__main__':
 clips=[('weapon_stand_idle',0),('weapon_run_s',5/30),('weapon_run_n',5/30),('weapon_crouch_idle',0),('ability_stand_cast',10/30),('melee_quick_1',7/30),('out_of_combat_stand_idle',0)];rows=measure(75,clips);maximum=max(-r['minimum_clearance_cm'] for r in rows if r['minimum_clearance_cm'] is not None);out={'build':75,'rear_torso_weight_threshold':.8,'sample_type':'vertices and face centroids; rear ray depth in torso bind axes','required_uniform_offset_cm_for_1cm_margin':max(0,maximum+1),'samples':rows,'native_physics_simulated':False};(ROOT/'reports/rear_clearance75.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
