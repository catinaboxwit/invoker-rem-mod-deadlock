"""Geometry/pose helpers for the original-proportion outfit restoration."""
import json,collections,copy
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm,transform
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from cape_support75 import constrained_worlds

SCALE=.44
def loadplan(build=90):return json.loads((ROOT/f'config/runtime_v{build}_plan.json').read_text())
def model(d):return next(e for e in d.elements if e.type=='DmeModel')
def names(d):return [j.name for j in model(d)['jointList']]
def mesh(d,name):return next(e for e in d.elements if e.type=='DmeMesh' and e.name==name)
def dag(d,m):return next(e for e in d.elements if e.type=='DmeDag' and e.get('shape')==m)
def triangulate(m):
    s=m['currentState'];pi=np.array(s['position$0Indices']);faces=[];corners=[];materials=[]
    for fs in m['faceSets']:
        poly=[]
        for c in fs['faces']:
            if c>=0:poly.append(int(c));continue
            for i in range(1,len(poly)-1):
                cc=[poly[0],poly[i],poly[i+1]];corners.append(cc);faces.append(pi[cc]);materials.append(fs['material']['mtlName'])
            poly=[]
    return np.array(faces),np.array(corners),materials
def data(d,m):
    s=m['currentState'];M=transform(dag(d,m)['transform']);pos=(M@np.c_[np.array(s['position$0']),np.ones(len(s['position$0']))].T).T[:,:3]*.0254;f,c,mats=triangulate(m);jc=int(s['jointCount']);ix=np.array(s['blendindices$0']).reshape(-1,jc);ws=np.array(s['blendweights$0']).reshape(ix.shape);ns=names(d);rows=[{ns[int(j)]:float(w) for j,w in zip(ii,ww) if w>1e-8} for ii,ww in zip(ix,ws)];uv=np.array(s['texcoord$0'])[np.array(s['texcoord$0Indices'])[c]]
    return {'positions':pos,'faces':f,'corners':c,'uv':uv,'rows':rows,'materials':mats,'frame':M,'used':np.unique(f)}
def quantize(row):
    row=sorted(((n,float(w)) for n,w in row.items() if w>1e-8),key=lambda x:-x[1])[:4];total=sum(w for n,w in row);v=np.array([w/total for n,w in row]);q=np.floor(v*255+.5).astype(int);q[int(q.argmax())]+=255-int(q.sum());return {n:float(w/255) for (n,_),w in zip(row,q) if w>0}
def mix(rows,weights):
    out={}
    for row,a in zip(rows,weights):
        for n,w in row.items():out[n]=out.get(n,0)+float(a*w)
    return quantize(out)
def skin_matrices(rows,deltas):return np.array([sum(w*deltas[n] for n,w in row.items()) for row in rows])
def pose(points,rows,deltas):return np.einsum('nij,nj->ni',skin_matrices(rows,deltas),np.c_[points,np.ones(len(points))])[:,:3]
def normals(points,faces):
    tri=points[faces];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);n=np.zeros_like(points)
    for k in range(3):np.add.at(n,faces[:,k],cross)
    return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12)

class Context:
    def __init__(self):
        self.plan=loadplan();self.hero=dm.load(str(Path(self.plan['content'])/self.plan['hero_dmx']));self.belt=dm.load(str(Path(self.plan['content'])/self.plan['belt_dmx']));self.g=Gltf(ROOT/'assets/compiled_review/v90_garments.gltf');self.body=next(p for p in self.g.primitives if p['material']=='invoker_kid_body' and len(p['faces'])>1000);sk=json.loads((ROOT/'reports/v90_model.json').read_text())['m_modelSkeleton'];self.frame=bind_world(sk)[sk['m_boneName'].index('root_motion')]@np.linalg.inv(self.g.rest[self.g.names['root_motion']]);self.w0=constrained_worlds(self.g,'weapon_stand_idle',0);self.bank=[]
        for clip in self.g.anim:
            end=max(float(self.g.acc(s['input'])[-1,0]) for s in self.g.anim[clip]['samplers'])
            for time in np.linspace(0,end,7):
                world=constrained_worlds(self.g,clip,time);align=self.frame@self.w0[self.g.names['spine_0']]@np.linalg.inv(world[self.g.names['spine_0']]);deltas={n:align@world[i]@np.linalg.inv(self.g.rest[i])@np.linalg.inv(self.frame) for n,i in self.g.names.items() if n is not None};deltas['Rem_Rig']=np.eye(4);bp=(align@np.c_[self.g.pose(self.body,world),np.ones(len(self.body['positions']))].T).T[:,:3];self.bank.append({'clip':clip,'time':float(time),'world':world,'align':align,'deltas':deltas,'body':bp})
        self.reference=next(r for r in self.bank if r['clip']=='weapon_stand_idle' and r['time']==0)
        self.ref=deltas={n:self.frame@self.w0[i]@np.linalg.inv(self.g.rest[i])@np.linalg.inv(self.frame) for n,i in self.g.names.items() if n is not None};deltas['Rem_Rig']=np.eye(4)
        # Source46 position indices remain stable through the accepted shirt edits.
        p46=loadplan(46);d46=dm.load(str(Path(p46['content'])/p46['hero_dmx']));old=data(d46,mesh(d46,'Invoker_Body'));g46=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');part=next(p for p in g46.primitives if p['material']=='invoker_kid_body');sk46=json.loads((ROOT/'reports/v46_model.json').read_text())['m_modelSkeleton'];F=bind_world(sk46)[sk46['m_boneName'].index('root_motion')]@np.linalg.inv(g46.rest[g46.names['root_motion']]);native=(F@np.c_[part['positions'],np.ones(len(part['positions']))].T).T[:,:3];comp=json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text());labels=np.full(len(native),-1,int)
        for i,c in enumerate(comp):labels[c['ids']]=i
        distance,ii=cKDTree(native).query(old['positions']);self.source_labels=np.where(distance<5e-6,labels[ii],-1);current=data(self.hero,mesh(self.hero,'Invoker_Body'));assert len(current['positions'])==len(old['positions']);native90=(self.frame@np.c_[self.body['positions'],np.ones(len(self.body['positions']))].T).T[:,:3];dist,idx=cKDTree(current['positions']).query(native90);assert dist.max()<5e-6;self.bodylabels=self.source_labels[idx];self.shirtfaces=self.body['faces'][(self.bodylabels[self.body['faces']]==0).all(1)];self.pantsfaces=self.body['faces'][(self.bodylabels[self.body['faces']]==1).all(1)];self.clothesfaces=np.r_[self.shirtfaces,self.pantsfaces];assert len(self.shirtfaces)>1000 and len(self.pantsfaces)>500
        self.components=comp

def map_original(current,original):
    """Map accessory corners back to the original shoulder's unchanged UVs."""
    lookup=collections.defaultdict(list)
    for face,uv in zip(original['faces'],original['uv']):
        for i,t in zip(face,uv):lookup[tuple(np.round(t,6))].append(int(i))
    result={};votes=collections.defaultdict(collections.Counter)
    for face,uv in zip(current['faces'],current['uv']):
        for i,t in zip(face,uv):
            options=lookup.get(tuple(np.round(t,6)))
            if not options:options=lookup.get(tuple(np.round([t[0],1-t[1]],6)))
            assert options,('missing original UV',t)
            for j in options:votes[int(i)][int(j)]+=1
    for i,c in votes.items():
        top=max(c.values());candidates=[j for j,v in c.items() if v==top];y=current['positions'][i,1];result[i]=min(candidates,key=lambda j:abs(np.sign(original['positions'][j,1])-np.sign(y)))
    return np.array([result[int(i)] for i in current['used']])

def ensure_bones(d,source,needed):
    from v23_native import hierarchy
    dst=model(d);src=model(source);sj,parents=hierarchy(src);dj,_=hierarchy(dst)
    def add(name):
        if name in dj:return
        parent=parents.get(name)
        if parent:add(parent)
        st=sj[name]['transform'];t=d.add_element(name,'DmeTransform');t['position']=dm.Vector3(list(st['position']));t['orientation']=dm.Quaternion(list(st['orientation']));j=d.add_element(name,'DmeJoint');j['transform']=t;j['children']=dm.make_array([],dm.Element);(dj[parent] if parent else dst)['children'].append(j);dst['jointList'].append(j);dj[name]=j
        for state in dst['baseStates']:
            v=d.add_element(name,'DmeTransform');v['position']=dm.Vector3(list(st['position']));v['orientation']=dm.Quaternion(list(st['orientation']));state['transforms'].append(v)
    for name in sorted(needed):add(name)

def replace_mesh(d,name,points,rows,faces,uv,material):
    """Create a closed native-space mesh while preserving its existing DAG frame."""
    m=mesh(d,name);M=transform(dag(d,m)['transform']);local=(np.linalg.inv(M)@np.c_[points/.0254,np.ones(len(points))].T).T[:,:3];corner=np.asarray(faces,int).flatten();s=d.add_element('bind','DmeVertexData');s['vertexFormat']=dm.make_array(['position$0','texcoord$0','blendindices$0','blendweights$0','normal$0'],str);s['jointCount']=4;s['flipVCoordinates']=True;s['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in local],dm.Vector3);s['position$0Indices']=dm.make_array(corner.tolist(),int);s['texcoord$0']=dm.make_array([dm.Vector2(v.tolist()) for v in np.asarray(uv).reshape(-1,2)],dm.Vector2);s['texcoord$0Indices']=dm.make_array(list(range(len(corner))),int);ns=names(d);index={n:i for i,n in enumerate(ns)};ii=[];ww=[]
    for row in rows:
        ordered=sorted(row.items(),key=lambda r:-r[1]);assert len(ordered)<=4;ii.extend([index[n] for n,w in ordered]+[0]*(4-len(ordered)));ww.extend([w for n,w in ordered]+[0.]*(4-len(ordered)))
    s['blendindices$0']=dm.make_array(ii,int);s['blendweights$0']=dm.make_array(ww,float);nn=normals(local,np.asarray(faces));s['normal$0']=dm.make_array([dm.Vector3(v.tolist()) for v in nn[corner]],dm.Vector3);s['normal$0Indices']=dm.make_array(list(range(len(corner))),int);mat=d.add_element(name+'_material91','DmeMaterial');mat['mtlName']=material;fs=d.add_element(name+'_faces91','DmeFaceSet');fs['material']=mat;fs['faces']=dm.make_array([c for i in range(len(faces)) for c in (i*3,i*3+1,i*3+2,-1)],int);m['currentState']=s;m['bindState']=s;m['baseStates']=dm.make_array([s],dm.Element);m['faceSets']=dm.make_array([fs],dm.Element);m['deltaStates']=dm.make_array([],dm.Element)
    return m
