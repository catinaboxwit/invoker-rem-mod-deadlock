"""Triangle narrow phase; BVH overlap alone is only a candidate query."""
import numpy as np

def crossing_pairs(va,fa,vb,fb,pairs,epsilon=1e-8):
    if not pairs:return []
    ids=np.array(pairs,int);a=np.asarray(va)[np.asarray(fa)[ids[:,0]]];b=np.asarray(vb)[np.asarray(fb)[ids[:,1]]];hit=np.zeros(len(ids),bool)
    def segments(x,tri):
        e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];out=np.zeros(len(x),bool)
        for i,j in ((0,1),(1,2),(2,0)):
            direction=x[:,j]-x[:,i];h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h);valid=abs(det)>1e-12;inv=np.divide(1.,det,out=np.zeros_like(det),where=valid);s=x[:,i]-tri[:,0];u=np.einsum('ij,ij->i',s,h)*inv;q=np.cross(s,e1);v=np.einsum('ij,ij->i',direction,q)*inv;t=np.einsum('ij,ij->i',e2,q)*inv;out|=valid&(u>=-epsilon)&(v>=-epsilon)&(u+v<=1+epsilon)&(t>=-epsilon)&(t<=1+epsilon)
        return out
    hit|=segments(a,b)|segments(b,a)
    na=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nb=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]);length=np.linalg.norm(na,axis=1);parallel=np.linalg.norm(np.cross(na,nb),axis=1)<1e-10;plane=np.max(abs(np.einsum('nij,nj->ni',b-a[:,0,None,:],na)),axis=1);coplanar=np.flatnonzero(parallel&(length>1e-10)&(plane<1e-8*length)&~hit)
    def cross2(x,y):return x[0]*y[1]-x[1]*y[0]
    def inside(p,t):
        s=[cross2(t[(k+1)%3]-t[k],p-t[k]) for k in range(3)]
        return min(s)>=-epsilon or max(s)<=epsilon
    for n in coplanar:
        drop=int(np.argmax(abs(na[n])));aa=np.delete(a[n],drop,axis=1);bb=np.delete(b[n],drop,axis=1);overlap=any(inside(p,bb) for p in aa) or any(inside(p,aa) for p in bb)
        for i in range(3):
            for j in range(3):
                r=aa[(i+1)%3]-aa[i];s=bb[(j+1)%3]-bb[j];den=cross2(r,s)
                if abs(den)>1e-12:
                    q=bb[j]-aa[i];t=cross2(q,s)/den;u=cross2(q,r)/den;overlap|=(-epsilon<=t<=1+epsilon and -epsilon<=u<=1+epsilon)
        hit[n]=overlap
    return [tuple(p) for p in ids[hit].tolist()]
