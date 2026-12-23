"""Evaluate the retained cape frame and added shoulder parent goals."""
import json,numpy as np
from pathlib import Path
from cape_goal49 import apply_goals as prior
from garment_frames47 import bind_world,native_pose_bank

def apply_goals(g,skeleton,world,frames):
 out=prior(g,skeleton,world,frames);native=native_pose_bank(g,skeleton,out);rest=bind_world(skeleton);names=skeleton['m_boneName'];root=names.index('root_motion');a=rest[root]@np.linalg.inv(g.rest[g.names['root_motion']]);spine=names.index('spine_3');config=json.loads((Path(__file__).resolve().parents[1]/'config/v51_layers.json').read_text())
 for n in config['upper_cape_constrained_to_shoulder']:
  i=names.index(n);matrix=native[spine]@np.linalg.inv(rest[spine])@rest[i];out[g.names[n]]=np.linalg.inv(a)@matrix@np.linalg.inv(rest[i])@a@g.rest[g.names[n]]
 return out
