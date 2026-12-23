"""Restore original surface lengths while preserving each cape part's center."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds,euler
from scipy.spatial.transform import Rotation
from cape_length73 import graph_data,normalize

old=json.loads((ROOT/'config/runtime_v72_plan.json').read_text());refplan=json.loads((ROOT/'config/runtime_v63_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.73-normal-cape-lengths',base='staging/v72_compiled',payload='staging/v73_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_capelength73'),game=str(sdk/'game/citadel_addons/invoker_rem_capelength73'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True);d=dm.load(str(source/old['hero_dmx']));rd=dm.load(str(Path(refplan['content'])/refplan['hero_dmx']));reference_mesh=next(e for e in rd.elements if e.type=='DmeMesh' and e.name=='PersonaCape60_Main');reference=np.array(reference_mesh['currentState']['position$0']);meshes={e.name:e for e in d.elements if e.type=='DmeMesh'}
parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];matrices={};report=[]
def change(mesh,ids,matrix):
 seen=set()
 for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
  if id(state) in seen:continue
  seen.add(id(state));points=np.array(state['position$0']);points[ids]=(matrix@np.c_[points[ids],np.ones(len(ids))].T).T[:,:3];state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in points],dm.Vector3)
  if 'normal$0' in state:
   pi=np.array(state['position$0Indices']);ni=np.array(state['normal$0Indices']);normals=np.array(state['normal$0']);selected=set(ids);linear=np.linalg.inv(matrix[:3,:3]).T;out=[]
   for pos,n in zip(pi,ni):
    v=linear@normals[n] if pos in selected else normals[n];v=v/np.linalg.norm(v);out.append(dm.Vector3(v.tolist()))
   state['normal$0']=dm.make_array(out,dm.Vector3);state['normal$0Indices']=dm.make_array(list(range(len(out))),int)
for part in parts:
 index=part['component'];mesh=meshes['DetachedShort72' if index==0 else 'PersonaCape60_Main'];ids,edges,roots=graph_data(reference_mesh,part['ids'],reference);current=np.array(mesh['currentState']['position$0'])[ids];matrix,row=normalize(current,reference[ids],edges,roots);matrices[index]=matrix;change(mesh,ids,matrix);after=np.array(mesh['currentState']['position$0'])[ids];assert np.linalg.norm(after.mean(0)-current.mean(0))<1e-5;row.update(component=index,center_shift_m=float(np.linalg.norm(after.mean(0)-current.mean(0))*.0254));report.append(row)
d.write(str(content/p['hero_dmx']),'binary',9)
rel='models/invoker_rem/personacape60/proxy_4.dmx';q=dm.load(str(source/rel));qm=next(e for e in q.elements if e.type=='DmeMesh')
for index,ids in [(0,np.arange(10,26)),(1,np.arange(0,10)),(2,np.arange(26,36))]:change(qm,ids,matrices[index])
q.write(str(content/rel),'binary',9)
model=next(e for e in d.elements if e.type=='DmeModel');joints,parents=hierarchy(model);world=worlds(joints,parents);path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text);short=np.array(meshes['DetachedShort72']['currentState']['position$0'])[parts[0]['ids']];guards=[n for n in walk(doc) if n.get('_class')=='ClothShapeBox' and n.get('name','').startswith('inner64_barrier_')]
for side in ('l','r'):
 rows=sorted([n for n in guards if f'_{side}_' in n['name']],key=lambda n:n['name']);pts=short[short[:,1]>=0] if side=='l' else short[short[:,1]<0];zmin,zmax=pts[:,2].min(),pts[:,2].max()
 for segment,n in enumerate(rows):
  lo=zmax-(segment+1)*(zmax-zmin)/3;hi=zmax-segment*(zmax-zmin)/3;patch=pts[(pts[:,2]>=lo)&(pts[:,2]<=hi)];basis=np.array([[0.,0.,-1.],[1.,0.,0.],[0.,-1.,0.]]);center=patch.mean(0);center[0]=patch[:,0].min()-.02/.0254;frame=np.eye(4);frame[:3,:3]=basis;frame[:3,3]=center;local=np.linalg.inv(world['spine_3'])@frame;n['origin']=local[:3,3].tolist();n['angles']=euler(Rotation.from_matrix(local[:3,:3]).as_quat());extent=np.ptp((patch-patch.mean(0))@basis,axis=0)+np.array([.05,.04,0])/.0254;extent[2]=.06/.0254;n['dimensions']=extent.tolist()
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n');shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v73_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build73';out.mkdir(exist_ok=True);(out/'authoring.json').write_text(json.dumps({'base_build':72,'reference_geometry':63,'centers_and_object_transforms_preserved':True,'lengths':report,'part_matrices':{str(k):v.tolist() for k,v in matrices.items()},'native_game_tested':False},indent=2));print('LENGTH73',json.dumps(report))
