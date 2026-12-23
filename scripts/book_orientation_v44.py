"""Native book RBF evaluation and source-skin helpers, in pillow_1 local units."""
import struct
import numpy as np
from scipy.spatial.transform import Rotation as R
from v23_native import dm,hierarchy,worlds
import lz4.block
import zstandard

def string_buffer(block):
    assert struct.unpack_from('<I',block)[0]==0x4b563305
    method=struct.unpack_from('<I',block,20)[0];assert method in (1,2)
    length,compressed=struct.unpack_from('<II',block,72)
    raw=lz4.block.decompress(block[120:120+compressed],uncompressed_size=length) if method==1 else zstandard.ZstdDecompressor().decompress(block[120:120+compressed],max_output_size=length)
    assert len(raw)==length
    return raw,compressed

def metadata_string(block):
    raw,_=string_buffer(block);length=struct.unpack_from('<I',block,28)[0]
    candidates=[s.decode() for s in raw[:length].split(b'\0') if b'persona_book_skeletal_open27' in s]
    assert len(candidates)==1
    return candidates[0]

def replace_metadata_string(block,text):
    raw,oldcompressed=string_buffer(block);length=struct.unpack_from('<I',block,28)[0];old=metadata_string(block).encode();assert raw[:length].count(old+b'\0')==1
    strings=raw[:length].replace(old+b'\0',text.encode()+b'\0');offset=length;changed=bytearray(strings);lanes=[]
    # Each auxiliary numeric lane has its own alignment. A longer string can
    # change the 8-byte padding even when the 4-byte lane remains aligned.
    for width,header_at in ((2,64),(4,32),(8,36)):
        count=struct.unpack_from('<I',block,header_at)[0]
        if not count:continue
        offset=(offset+width-1)//width*width;lane=raw[offset:offset+count*width];assert len(lane)==count*width;offset+=len(lane);lanes.append((width,lane))
        while len(changed)%width:changed.append(0)
        changed.extend(lane)
    assert offset==len(raw)
    changed=bytes(changed);method=struct.unpack_from('<I',block,20)[0];compressed=lz4.block.compress(changed,store_size=False) if method==1 else zstandard.ZstdCompressor(level=3).compress(changed);header=bytearray(block[:120])
    for offset,value in [(28,len(strings)),(48,len(changed)+struct.unpack_from('<I',block,80)[0]),(52,len(compressed)+struct.unpack_from('<I',block,84)[0]),(72,len(changed)),(76,len(compressed))]:struct.pack_into('<I',header,offset,value)
    assert struct.unpack_from('<I',block,56)[0]==0 # no binary blob tail
    out=bytes(header)+compressed+block[120+oldcompressed:];after,_=string_buffer(out);offset=len(strings)
    for width,lane in lanes:
        offset=(offset+width-1)//width*width;assert after[offset:offset+len(lane)]==lane;offset+=len(lane)
    assert offset==len(after) and metadata_string(out)==text
    return out

def token(name):
    b=name.lower().encode();h=0x31415926^len(b);m=0x5bd1e995;i=0
    while i+4<=len(b):
        k=struct.unpack_from('<I',b,i)[0];k=k*m&0xffffffff;k^=k>>24;k=k*m&0xffffffff;h=(h*m&0xffffffff)^k;i+=4
    if i<len(b):h=((h^int.from_bytes(b[i:],'little'))*m)&0xffffffff
    h^=h>>13;h=h*m&0xffffffff;return h^(h>>15)

class Driver:
    def __init__(self,c):
        self.c=c;self.points=np.array([x['m_inputValue'] for x in c['m_inputList']]);self.inv=np.linalg.inv(np.linalg.norm(self.points[:,None]-self.points[None,:],axis=2));self.values=np.array([x['m_outputTransformList'] for x in c['m_inputList']]);q=self.values[:,:,4:8].copy();q*=np.where(np.sum(q*q[0],axis=2)<0,-1.,1.)[:,:,None];length=np.linalg.norm(q[:,:,:3],axis=2);self.logs=q[:,:,:3]*np.divide(2*np.arctan2(length,q[:,:,3]),length,out=np.zeros_like(length),where=length>1e-8)[:,:,None]
    def at(self,z):
        w=self.inv@np.linalg.norm(self.points-np.array([*self.points[0,:2],z]),axis=1);total=w.sum();out=np.zeros(self.values.shape[1:]);out[:,:3]=np.einsum('s,sni->ni',w,self.values[:,:,:3]);out[:,3]=1.;out[:,4:8]=R.from_rotvec(np.einsum('s,sni->ni',w,self.logs)/(total if total>0 else 1)).as_quat();return out

class Skin:
    def __init__(self,path,c):
        d=dm.load(str(path));m=next(e for e in d.elements if e.type=='DmeModel');mesh=next(e for e in d.elements if e.type=='DmeMesh');v=mesh['currentState'];j,parents=hierarchy(m);bind=worlds(j,parents);names=[n.name for n in m['jointList']];self.slaves=[n['m_nBoneHash'] for n in c['m_slaves']];self.joint={token(n):n for n in names};self.root=self.slaves.index(token('iv_book27_root'));self.pos=np.array(v['position$0']);self.weights=np.array(v['blendweights$0']).reshape(-1,v['jointCount']);self.indices=np.array(v['blendindices$0']).reshape(-1,v['jointCount']);self.local={i:np.c_[self.pos,np.ones(len(self.pos))]@np.linalg.inv(bind[n]).T for i,n in enumerate(names)};self.slot={i:self.slaves.index(token(n)) for i,n in enumerate(names) if token(n) in self.slaves}
        fs=next(f for f in mesh['faceSets'] if 'invoker_kid_book' in f['material']['mtlName']);self.core=np.array(sorted({int(i) for i in fs['faces'] if i>=0}));assert all(i in self.slot for i in np.unique(self.indices[self.core][self.weights[self.core]>0]))
    def core_positions(self,poses):
        result=np.zeros((len(self.core),3));ids=self.indices[self.core];weights=self.weights[self.core]
        for joint,slot in self.slot.items():
            weight=np.sum(np.where(ids==joint,weights,0),axis=1)
            if np.max(weight)==0:continue
            p=poses[slot];result+=weight[:,None]*(R.from_quat(p[4:8]).apply(self.local[joint][self.core,:3])+p[:3])
        return result

def flipped(poses,skin,local_normal,z):
    u=np.clip((z-40)/8,0,1);blend=u*u*(3-2*u);normal=R.from_quat(poses[skin.root,4:8]).apply(local_normal);rot=R.from_rotvec(normal*np.pi*blend);center=skin.core_positions(poses).mean(0);out=poses.copy();out[:,:3]=rot.apply(poses[:,:3]-center)+center;out[:,4:8]=(rot*R.from_quat(poses[:,4:8])).as_quat();return out,rot,center
