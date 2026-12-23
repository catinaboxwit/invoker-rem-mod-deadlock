"""glTF FK/linear skinning for comparative surface strain; no cloth simulation."""
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R

class Gltf:
    def __init__(self,path):
        self.path=Path(path);self.g=json.loads(self.path.read_text());self.buffers=[(self.path.parent/b['uri']).read_bytes() for b in self.g['buffers']];self.cache={};self.nodes=self.g['nodes'];self.parents={c:i for i,n in enumerate(self.nodes) for c in n.get('children',[])};self.names={n.get('name'):i for i,n in enumerate(self.nodes)};self.anim={a['name'].replace('\\','/').split('/')[-1]:a for a in self.g.get('animations',[])};self.rest=self.worlds();self.primitives=[]
        for ni,n in enumerate(self.nodes):
            if 'mesh' not in n or 'skin' not in n:continue
            skin=self.g['skins'][n['skin']];bind=self.acc(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
            for p in self.g['meshes'][n['mesh']]['primitives']:
                a=p['attributes'];positions=self.acc(a['POSITION']);ids=self.acc(a['JOINTS_0']).astype(int);weights=self.acc(a['WEIGHTS_0']);faces=self.acc(p['indices']).astype(int).reshape(-1,3);used=np.unique(faces);edges=np.unique(np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[0,2]]],axis=1),axis=0);lengths=np.linalg.norm(positions[edges[:,0]]-positions[edges[:,1]],axis=1);edges=edges[lengths>.002];self.primitives.append({'material':self.g['materials'][p['material']]['name'] if 'material' in p else 'unnamed','positions':positions,'ids':ids,'weights':weights,'faces':faces,'edges':edges,'used':used,'joints':skin['joints'],'bind':bind,'uv':self.acc(a['TEXCOORD_0'])})
    def acc(self,i):
        if i in self.cache:return self.cache[i]
        a=self.g['accessors'][i];v=self.g['bufferViews'][a['bufferView']];dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];dtype={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']];size=np.dtype(dtype).itemsize;offset=v.get('byteOffset',0)+a.get('byteOffset',0);out=np.ndarray((a['count'],dim),dtype=dtype,buffer=self.buffers[v['buffer']],offset=offset,strides=(v.get('byteStride',dim*size),size)).copy();self.cache[i]=out;return out
    def worlds(self,clip=None,time=0):
        count=len(self.nodes);t=np.array([n.get('translation',[0,0,0]) for n in self.nodes],float);q=np.array([n.get('rotation',[0,0,0,1]) for n in self.nodes],float);s=np.array([n.get('scale',[1,1,1]) for n in self.nodes],float)
        if clip:
            a=self.anim[clip]
            for c in a['channels']:
                path=c['target']['path']
                if path not in ('translation','rotation','scale'):continue
                sample=a['samplers'][c['sampler']];times=self.acc(sample['input'])[:,0];values=self.acc(sample['output']);j=min(max(int(np.searchsorted(times,time,side='right'))-1,0),len(times)-1);k=min(j+1,len(times)-1);u=0 if j==k else float(np.clip((time-times[j])/(times[k]-times[j]),0,1));v=values[j].astype(float);other=values[k].astype(float)
                if path=='rotation' and np.dot(v,other)<0:other=-other
                out=v*(1-u)+other*u
                if path=='rotation':out/=np.linalg.norm(out)
                {'translation':t,'rotation':q,'scale':s}[path][c['target']['node']]=out
        local=np.tile(np.eye(4),(count,1,1));local[:,:3,:3]=R.from_quat(q).as_matrix()*s[:,None,:];local[:,:3,3]=t
        for i,n in enumerate(self.nodes):
            if 'matrix' in n:local[i]=np.array(n['matrix']).reshape(4,4).T
        world=np.zeros_like(local);done=set()
        def visit(i):
            if i not in done:
                world[i]=(visit(self.parents[i]) if i in self.parents else np.eye(4))@local[i];done.add(i)
            return world[i]
        for i in range(count):visit(i)
        return world
    def pose(self,p,world):
        mat=world[p['joints']]@p['bind'];pos=np.c_[p['positions'],np.ones(len(p['positions']))];result=np.zeros((len(pos),3))
        for k in range(4):result+=p['weights'][:,k,None]*np.einsum('nij,nj->ni',mat[p['ids'][:,k]],pos)[:,:3]
        return result

def edge_stats(p,positions,mask=None):
    edges=p['edges'];rest=np.linalg.norm(p['positions'][edges[:,0]]-p['positions'][edges[:,1]],axis=1);now=np.linalg.norm(positions[edges[:,0]]-positions[edges[:,1]],axis=1);ratio=now/rest
    if mask is not None:ratio=ratio[mask[edges].all(axis=1)]
    if not len(ratio):return None
    return {'edges':len(ratio),'p01':float(np.quantile(ratio,.01)),'p50':float(np.median(ratio)),'p95':float(np.quantile(ratio,.95)),'p99':float(np.quantile(ratio,.99)),'max':float(ratio.max()),'above_1_3':int(np.sum(ratio>1.3)),'below_0_7':int(np.sum(ratio<.7))}
