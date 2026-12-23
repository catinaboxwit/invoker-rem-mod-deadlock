"""Smooth upper-back recess in native model meters; front and limbs excluded."""
import numpy as np
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def weight(points):
 p=np.asarray(points);return (p[:,0]<-.08)*smooth((p[:,2]-.60)/.08)*(1-smooth((p[:,2]-.87)/.06))*(1-smooth((abs(p[:,1])-.15)/.09))
def deform(points,depth,support=None):
 out=np.array(points,copy=True);factor=weight(points)*(smooth((np.asarray(support)-.5)/.4) if support is not None else 1);out[:,0]+=depth*factor;return out
