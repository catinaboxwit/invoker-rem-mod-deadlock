"""Compare animated cloth goal frames in native model axes; no physics solver."""
import numpy as np
from scipy.spatial.transform import Rotation as R

def bind_world(skeleton):
    out=[]
    for i,name in enumerate(skeleton['m_boneName']):
        m=np.eye(4);m[:3,:3]=R.from_quat(skeleton['m_boneRotParent'][i]).as_matrix();m[:3,3]=np.array(skeleton['m_bonePosParent'][i])*.0254;parent=skeleton['m_nParent'][i];out.append(out[parent]@m if parent>=0 else m)
    return np.array(out)

def native_pose_bank(g,skeleton,world):
    names=skeleton['m_boneName'];native=bind_world(skeleton);root=names.index('root_motion');globalframe=native[root]@np.linalg.inv(g.rest[g.names['root_motion']]);result=[]
    for i,name in enumerate(names):
        node=g.names[name];result.append(globalframe@world[node]@np.linalg.inv(globalframe@g.rest[node])@native[i])
    return np.array(result)

def orient_right(poses,skeleton,frames):
    names=skeleton['m_boneName'];parents=skeleton['m_nParent'];out=poses.copy();root=names.index('root_motion')
    for frame in frames:
        index=names.index(frame['bone']);current=R.from_matrix(out[index,:3,:3]);target=R.from_matrix(out[root,:3,:3])*R.from_quat(frame['target_quaternion']);goal=R.from_rotvec((target*current.inv()).as_rotvec()*frame['weight'])*current;m=out[index].copy();m[:3,:3]=goal.as_matrix();delta=m@np.linalg.inv(out[index]);out[index]=m
        for i in range(len(names)):
            if i==index:continue
            parent=parents[i]
            while parent>=0 and parent!=index:parent=parents[parent]
            if parent==index:out[i]=delta@out[i]
    return out
