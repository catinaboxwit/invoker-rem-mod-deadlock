"""Small native-DMX transform helpers shared by the hand and movement authoring."""
import importlib.util,math
import numpy as np
from scipy.spatial.transform import Rotation as R,Slerp
from runtime_common import ROOT
s=importlib.util.spec_from_file_location('dm23',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(s);s.loader.exec_module(dm)
def transform(t):
 m=np.eye(4);m[:3,:3]=R.from_quat(list(t['orientation'])).as_matrix();m[:3,3]=list(t['position']);return m
def hierarchy(model):
 joints={j.name:j for j in model['jointList'] if j.type=='DmeJoint'};parents={c.name:j.name for j in joints.values() for c in j.get('children',[]) if c.name in joints};return joints,parents
def worlds(joints,parents,locals=None):
 out={}
 def get(n):
  if n not in out:out[n]=(get(parents[n]) if n in parents else np.eye(4))@(locals[n] if locals is not None else transform(joints[n]['transform']))
  return out[n]
 for n in joints:get(n)
 return out
def euler(q):
 yaw,pitch,roll=R.from_quat(q).as_euler('ZYX',degrees=True);return [float(pitch),float(yaw),float(roll)]
def channels(doc):return {(c['toElement'].name,c['toAttribute']):c for e in doc.elements if e.type=='DmeChannelsClip' for c in e['channels']}
def sample(c,t):
 layer=c['log']['layers'][0];times=np.array([float(x) for x in layer['times']]);values=np.array([list(v) if not isinstance(v,(float,int)) else v for v in layer['values']]);t=np.clip(t,times[0],times[-1]);j=int(np.searchsorted(times,t,side='right')-1);k=min(j+1,len(times)-1);u=0. if j==k else (t-times[j])/(times[k]-times[j])
 if c['toAttribute']=='orientation':return R.from_quat(values[j]).as_quat() if j==k else Slerp([0,1],R.from_quat([values[j],values[k]]))([u]).as_quat()[0]
 return values[j]*(1-u)+values[k]*u
def set_layer(c,values):
 layer=c['log']['layers'][0];kind=dm.Quaternion if c['toAttribute']=='orientation' else dm.Vector3;layer['values']=dm.make_array([kind(list(map(float,v))) for v in values],kind)
