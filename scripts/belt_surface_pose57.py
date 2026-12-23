"""Evaluate the compiled native rear-belt Parent constraints for offline QA."""
import json,numpy as np
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT
from garment_frames47 import bind_world,native_pose_bank

class BeltSurface:
 def __init__(self,g):
  self.g=g;self.sk=json.loads((ROOT/'reports/v57_model.json').read_text())['m_modelSkeleton'];self.names=self.sk['m_boneName'];self.bind=bind_world(self.sk);self.rules=json.loads((ROOT/'reports/v57_belt_constraints.json').read_text());i=self.names.index('root_motion');self.A=self.bind[i]@np.linalg.inv(g.rest[g.names['root_motion']]);self.invA=np.linalg.inv(self.A)
 def native(self,world):
  n=native_pose_bank(self.g,self.sk,world)
  for rule in self.rules:
   positions=[];quats=[];weights=[]
   for t in rule['targets']:
    b=n[self.names.index(t['bone'])];positions.append((b@np.r_[np.array(t['offset'])*.0254,1])[:3]);quats.append((R.from_matrix(b[:3,:3])*R.from_quat(t['rotation'])).as_quat());weights.append(t['weight'])
   quats=np.array(quats);quats[np.dot(quats,quats[0])<0]*=-1;q=np.average(quats,axis=0,weights=weights);q/=np.linalg.norm(q);m=np.eye(4);m[:3,:3]=R.from_quat(q).as_matrix();m[:3,3]=np.average(positions,axis=0,weights=weights);n[self.names.index(rule['slave'])]=m
  return n
 def apply(self,world):
  n=self.native(world);out=world.copy()
  for r in self.rules:
   name=r['slave'];i=self.names.index(name);out[self.g.names[name]]=self.invA@n[i]@np.linalg.inv(self.bind[i])@self.A@self.g.rest[self.g.names[name]]
  return out
