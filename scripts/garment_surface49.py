"""Actual triangle ray queries and semantic waist/panel selections."""
import numpy as np

def ray_hits(points,origins,directions,triangles):
    """Outermost positive ray/triangle hit, with triangle and barycentric data."""
    a=triangles[:,0];e1=triangles[:,1]-a;e2=triangles[:,2]-a;out=[]
    for origin,direction in zip(origins,directions):
        h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h);valid=abs(det)>1e-9;inv=np.divide(1.,det,out=np.zeros_like(det),where=valid);s=origin-a;u=inv*np.einsum('ij,ij->i',s,h);q=np.cross(s,e1);v=inv*(q@direction);t=inv*np.einsum('ij,ij->i',e2,q);valid&=(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)&(t>0)&(t<1.)
        ids=np.flatnonzero(valid)
        if len(ids):
            j=ids[np.argmax(t[ids])];out.append((float(t[j]),int(j),[1-float(u[j])-float(v[j]),float(u[j]),float(v[j])]))
        else:out.append((None,None,None))
    return out

def waist_masks(p,component_ids):
    uv=p['uv'];pos=p['positions'];u=uv[:,0]%1;v=uv[:,1];main=np.zeros(len(pos),bool);main[component_ids]=1
    brown=main&(u>.065)&(u<.61)&(v>.395)&(v<.485)&(pos[:,1]<.62)
    blue=main&(u<.65)&(v>=.485)&(v<.785)&(pos[:,1]<.60)
    shirt=main&(u<.65)&(v<.395)&(pos[:,1]>.47)&(pos[:,1]<.83)
    return brown,blue,shirt

def row_weights(g,p,index):
    names=[g.nodes[n]['name'] for n in p['joints']]
    return {names[j]:float(w) for j,w in zip(p['ids'][index],p['weights'][index]) if w>1e-7}

def merged_weights(g,p,indices,bary):
    out={}
    for i,b in zip(indices,bary):
        for n,w in row_weights(g,p,i).items():out[n]=out.get(n,0)+w*b
    return out
