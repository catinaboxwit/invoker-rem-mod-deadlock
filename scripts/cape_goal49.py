"""Reconstruct the compiled Orient goals, without running native cloth physics."""
import numpy as np
from garment_frames47 import bind_world,native_pose_bank,orient_right

def apply_goals(g,skeleton,world,frames):
    rest=bind_world(skeleton);root=skeleton['m_boneName'].index('root_motion');a=rest[root]@np.linalg.inv(g.rest[g.names['root_motion']]);changed=orient_right(native_pose_bank(g,skeleton,world),skeleton,frames);out=world.copy()
    for i,n in enumerate(skeleton['m_boneName']):
        out[g.names[n]]=np.linalg.inv(a)@changed[i]@np.linalg.inv(rest[i])@a@g.rest[g.names[n]]
    return out
