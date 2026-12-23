"""Surface-path measurements on the original cape topology, welding tiny seams."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

def graph_data(mesh,ids,reference):
 ids=np.array(ids);lookup={j:i for i,j in enumerate(ids)};pi=np.array(mesh['currentState']['position$0Indices']);corners=np.array([i for f in mesh['faceSets'] for i in f['faces'] if i>=0]).reshape(-1,3);tri=pi[corners];tri=tri[np.isin(tri,ids).all(1)]
 edges=np.unique(np.sort(np.r_[tri[:,[0,1]],tri[:,[1,2]],tri[:,[0,2]]],axis=1),axis=0);edges=np.array([[lookup[a],lookup[b]] for a,b in edges]);weld=cKDTree(reference[ids]).query_pairs(.01,output_type='ndarray');edges=np.r_[edges,weld]
 roots=np.flatnonzero(reference[ids,2]>reference[ids,2].max()-.02/.0254)
 return ids,edges,roots

def distances(points,edges,roots):
 weights=np.maximum(np.linalg.norm(points[edges[:,0]]-points[edges[:,1]],axis=1),1e-9);g=coo_matrix((np.r_[weights,weights],(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(points),len(points))).tocsr();out=dijkstra(g,indices=roots,min_only=True);assert np.isfinite(out).all();return out

def normalize(current,reference,edges,roots):
 rd=distances(reference,edges,roots);target=rd.max();tip=rd>target*.95;center=current.mean(0);axis=current[tip].mean(0)-current[roots].mean(0);axis/=np.linalg.norm(axis)
 def transform(scale):return current+(scale-1)*((current-center)@axis)[:,None]*axis
 lo,hi=.02,5.
 assert distances(transform(lo),edges,roots).max()<target<distances(transform(hi),edges,roots).max()
 for _ in range(40):
  scale=(lo+hi)*.5
  if distances(transform(scale),edges,roots).max()<target:lo=scale
  else:hi=scale
 scale=(lo+hi)*.5;linear=np.eye(3)+(scale-1)*np.outer(axis,axis);matrix=np.eye(4);matrix[:3,:3]=linear;matrix[:3,3]=center-linear@center
 return matrix,{'reference_surface_length_m':float(target*.0254),'before_surface_length_m':float(distances(current,edges,roots).max()*.0254),'after_surface_length_m':float(distances(transform(scale),edges,roots).max()*.0254),'length_axis_scale':float(scale),'center_source_units':center.tolist(),'axis':axis.tolist()}
