"""Offline buckle/tuck checks. No runtime collision or solver changes."""
import numpy as np

def crossings(ap,af,bp,bf,tolerance=1e-8):
    """Triangle edge/surface intersections after an AABB broad phase."""
    a,b=ap[af],bp[bf];alo,ahi=a.min(1),a.max(1);blo,bhi=b.min(1),b.max(1);pairs=[]
    for i,tri in enumerate(a):
        js=np.flatnonzero((blo<=ahi[i]+tolerance).all(1)&(bhi>=alo[i]-tolerance).all(1))
        if not len(js):continue
        aa=np.broadcast_to(tri,(len(js),3,3));bb=b[js];hit=np.zeros(len(js),bool)
        for source,target in ((aa,bb),(bb,aa)):
            e1=target[:,1]-target[:,0];e2=target[:,2]-target[:,0]
            for u,v in ((0,1),(1,2),(2,0)):
                direction=source[:,v]-source[:,u];h=np.cross(direction,e2);det=(e1*h).sum(1);valid=abs(det)>1e-12;inv=np.divide(1.,det,out=np.zeros_like(det),where=valid);s=source[:,u]-target[:,0];x=(s*h).sum(1)*inv;q=np.cross(s,e1);y=(direction*q).sum(1)*inv;t=(e2*q).sum(1)*inv
                hit|=valid&(x>=-tolerance)&(y>=-tolerance)&(x+y<=1+tolerance)&(t>=-tolerance)&(t<=1+tolerance)
        pairs.extend((i,int(j)) for j in js[hit])
    return pairs

def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
