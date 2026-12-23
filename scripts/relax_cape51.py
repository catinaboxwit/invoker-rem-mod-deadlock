"""Fit cape layers with ARAP and bounded original cloth-edge lengths."""
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import factorized

def relax(original,target,edges,fixed,fit):
 n=len(original);edges=np.array(sorted(edges),int);a,b=edges.T;old=original[a]-original[b];length=np.linalg.norm(old,axis=1);w=1/np.maximum(length,.1);deg=np.bincount(np.r_[a,b],weights=np.r_[w,w],minlength=n);pw=deg*np.where(fixed,10000.,np.where(fit,.6,.015));L=coo_matrix((np.r_[w,w,-w,-w],(np.r_[a,b,a,b],np.r_[a,b,b,a])),shape=(n,n)).tocsc();solve=factorized(L+diags(pw));p=target.copy()
 for iteration in range(45):
  new=p[a]-p[b];cov=np.zeros((n,3,3));term=w[:,None,None]*old[:,:,None]*new[:,None,:];np.add.at(cov,a,term);np.add.at(cov,b,term);u,sv,vt=np.linalg.svd(cov);rot=vt.transpose(0,2,1)@u.transpose(0,2,1);bad=np.linalg.det(rot)<0;vt[bad,-1]*=-1;rot=vt.transpose(0,2,1)@u.transpose(0,2,1);rhs=pw[:,None]*target;v=np.einsum('nij,nj->ni',(rot[a]+rot[b])*.5,old)*w[:,None];np.add.at(rhs,a,v);np.add.at(rhs,b,-v);p=np.column_stack([solve(rhs[:,axis]) for axis in range(3)]);p[fixed]=target[fixed]
 # Project original edge lengths; a gentle target pull chooses the fold,
 # then pure constraints finish the fit. Static shoulder anchors stay fixed.
 batches=[];touched=[]
 for aa,bb,ll in zip(a,b,length):
  for rows,used in zip(batches,touched):
   if aa not in used and bb not in used:rows.append((aa,bb,ll));used.update([aa,bb]);break
  else:batches.append([(aa,bb,ll)]);touched.append({aa,bb})
 mass=np.where(fixed,0.,1.)
 for iteration in range(1000):
  if iteration<700:p[fit]+=(target[fit]-p[fit])*.001
  for rows in batches:
   data=np.array(rows);aa=data[:,0].astype(int);bb=data[:,1].astype(int);d=p[bb]-p[aa];ll=np.linalg.norm(d,axis=1);want=np.clip(ll,data[:,2]*.98,data[:,2]*1.02);change=d*np.divide(ll-want,np.maximum(ll,1e-9))[:,None];ratio=np.divide(mass[aa],mass[aa]+mass[bb],out=np.zeros(len(aa)),where=mass[aa]+mass[bb]>0);p[aa]+=change*ratio[:,None];p[bb]-=change*(1-ratio)[:,None]
  p[fixed]=target[fixed]
 ratio=np.linalg.norm(p[a]-p[b],axis=1)/length
 return p,{'edge_count':len(edges),'edge_ratio_min':float(ratio.min()),'edge_ratio_max':float(ratio.max()),'target_fit_error_max_m':float(np.linalg.norm(p-target,axis=1).max()*.0254),'method':'45 ARAP iterations then 1000 original-edge length projections'}
