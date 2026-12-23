"""Bake real Persona opening frames as eight incremental model morphs.

Source root travel is removed. The original carry/grip binding is retained;
closure belts split at the fastening seam and follow their respective covers.
"""
import json,math
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from v23_native import dm,R,hierarchy,worlds,transform,channels,sample
plan=json.loads((ROOT/'config/runtime_v24_plan.json').read_text());CONTENT=Path(plan['content']);refdir=ROOT/'assets/v24_reference/dota/models/heroes/invoker_kid';source=dm.load(str(refdir/'invoker_kid_book_invoker_kid_book_model.dmx'));smodel=next(e for e in source.elements if e.type=='DmeModel');sm=next(e for e in source.elements if e.type=='DmeMesh');sv=sm['currentState'];sj,sp=hierarchy(smodel);bind=worlds(sj,sp);snames=[j.name for j in smodel['jointList']];sc=channels(dm.load(str(refdir/'invoker_kid_book_idle_rare_2_book.dmx')));srcpos=np.array([list(p) for p in sv['position$0']]);srcnorm=np.array([list(n) for n in sv['normal$0']]);sourceposes=[];sourcenorms=[];boneposes=[]
for t in np.linspace(1.9,2.5,9):
 loc={n:transform(j['transform']) for n,j in sj.items()}
 for (n,a),c in sc.items():
  if a=='position':loc[n][:3,3]=sample(c,t)
  elif a=='orientation':loc[n][:3,:3]=R.from_quat(sample(c,t)).as_matrix()
 w=worlds(sj,sp,loc);rootinv=np.linalg.inv(w['root']);skin={n:rootinv@w[n]@np.linalg.inv(bind[n]) for n in sj};pout=[];nout=[]
 for i,p in enumerate(srcpos):
  out=np.zeros(3);normal=np.zeros(3)
  for idx,weight in zip(sv['blendindices$0'][i*sv['jointCount']:(i+1)*sv['jointCount']],sv['blendweights$0'][i*sv['jointCount']:(i+1)*sv['jointCount']]):
   if weight:out+=weight*(skin[snames[idx]]@np.r_[p,1])[:3];normal+=weight*(skin[snames[idx]][:3,:3]@srcnorm[i])
  pout.append(out);nout.append(normal/max(1e-12,np.linalg.norm(normal)))
 sourceposes.append(np.array(pout));sourcenorms.append(np.array(nout));boneposes.append({n:rootinv@w[n] for n in ('page_r','page_l')})
oldplan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());book=dm.load(str(Path(oldplan['content'])/oldplan['native_case_dmx']));book.allow_random_ids=True;mesh=next(e for e in book.elements if e.type=='DmeMesh');v=mesh['currentState'];model=next(e for e in book.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];P0=names.index('pillow_0');P1=names.index('pillow_1');survey=json.loads((ROOT/'reports/v22_case_components.json').read_text());center=np.array(survey['center']);axes=np.array(survey['axes']);oldpos=np.array([list(p) for p in v['position$0']]);oldnormal=np.array([list(p) for p in v['normal$0']]);oldUV=np.array([list(p) for p in v['texcoord$0']]);bodycanon=(oldpos[:192]-center)@axes.T;mid=(bodycanon.min(0)+bodycanon.max(0))/2
B=np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]]);scale=.5;closedcanon=sourceposes[0]@B.T*scale;cmin=closedcanon.min(0);cmax=closedcanon.max(0);cmid=(cmin+cmax)/2;linear=axes.T@B*scale;F=np.eye(4);F[:3,:3]=linear;F[:3,3]=center+axes.T@(mid-cmid);invF=np.linalg.inv(F)
poses=[p@linear.T+F[:3,3] for p in sourceposes];normposes=[n@(axes.T@B).T for n in sourcenorms];uv=[list(sv['texcoord$0'][i]) for i in sv['texcoord$0Indices']];skin=[{P1:1.} for p in poses[0]];faces=[[],[],[]];stationary=[False]*len(poses[0])
def tris(fs):
 out=[];p=[]
 for i in fs['faces']:
  if i==-1:
   for j in range(1,len(p)-1):out.append([p[0],p[j],p[j+1]])
   p=[]
  else:p.append(int(i))
 return out
for fs in sm['faceSets']:
 for tri in tris(fs):faces[0].extend(tri+[-1])
oldskin=[]
for i in range(len(oldpos)):
 row={}
 for idx,w in zip(v['blendindices$0'][i*4:i*4+4],v['blendweights$0'][i*4:i*4+4]):
  if w:row[idx]=row.get(idx,0)+w
 oldskin.append(row)
newhalf=(cmax-cmin)/2;oldhalf=(bodycanon.max(0)-bodycanon.min(0))/2
grip_pivot=np.mean([p for p,w in zip(oldpos,oldskin) if w.get(P0,0.)>.99],axis=0)
def refit(p,w0=0.):
 canonical=(p-center)@axes.T;q=mid+(canonical-mid)*(newhalf/oldhalf);return p*w0+(center+q@axes)*(1-w0)
def moved(p,normal,weight,page,k):
 delta=F@boneposes[k][page]@np.linalg.inv(boneposes[0][page])@invF;q=(delta@np.r_[p,1])[:3];n=delta[:3,:3]@normal
 return p*weight+q*(1-weight),normal*weight+n*(1-weight)
def emit(poly,material,opening=True):
 base=len(uv)
 # Choose one actual source cover for the complete polygon. Closed cover
 # vertices overlap along the hinge; a per-vertex sign test tears straps.
 rootcenter=(invF@np.r_[np.mean([refit(np.array(a[0]),a[3].get(P0,0.)) for a in poly],axis=0),1])[:3]
 nearest=int(np.argmin(np.sum((sourceposes[0]-rootcenter)**2,axis=1)))
 influence={}
 for idx,weight in zip(sv['blendindices$0'][nearest*sv['jointCount']:(nearest+1)*sv['jointCount']],sv['blendweights$0'][nearest*sv['jointCount']:(nearest+1)*sv['jointCount']]):
  if weight:influence['page_r' if 1<=idx<=5 else 'page_l']=influence.get('page_r' if 1<=idx<=5 else 'page_l',0)+weight
 page=max(influence,key=influence.get)
 for p,n,t,w in poly:
  p=refit(np.array(p),w.get(P0,0.));n=np.array(n);uv.append(list(t));skin.append(w);stationary.append(not opening)
  for k in range(9):
   q,normal=moved(p,n,w.get(P0,0.),page,k) if opening else (p+(grip_pivot-p)*(.75*k/8)*(1-w.get(P0,0.)),n);poses[k]=np.vstack([poses[k],q]);normposes[k]=np.vstack([normposes[k],normal/max(1e-12,np.linalg.norm(normal))])
 for i in range(1,len(poly)-1):faces[material].extend([base,base+i,base+i+1,-1])
def clip(poly,sign):
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  da=((np.array(a[0])-center)@axes.T)[2]-mid[2];db=((np.array(b[0])-center)@axes.T)[2]-mid[2];insideA=sign*da>=-1e-8;insideB=sign*db>=-1e-8
  if insideA:out.append(a)
  if insideA!=insideB:
   t=da/(da-db);out.append((np.array(a[0])*(1-t)+np.array(b[0])*t,np.array(a[1])*(1-t)+np.array(b[1])*t,np.array(a[2])*(1-t)+np.array(b[2])*t,{P1:1.}))
 return out
for material,fs in enumerate(mesh['faceSets']):
 if material==0:continue
 for tri in tris(fs):
  poly=[(oldpos[i],oldnormal[i],oldUV[i],oldskin[i]) for i in tri];held=material==1 and min(tri)<5262
  if held:emit(poly,material,False)
  else:
   for side in (-1,1):
    part=clip(poly,side)
    if len(part)>=3:emit(part,material,True)
reading=ROOT/'config/v24_reading_fit.json'
if reading.exists():
 from scipy.spatial.transform import Slerp
 H=np.array(json.loads(reading.read_text())['native_rest_correction']);factor=np.cbrt(np.linalg.det(H[:3,:3]));rotation=R.from_matrix(H[:3,:3]/factor);pivot=poses[0][:len(srcpos)].mean(0);shift=(H@np.r_[pivot,1])[:3]-pivot;fixed_weight=np.array([1. if hold else w.get(P0,0.) for w,hold in zip(skin,stationary)])[:,None]
 for k in range(1,9):
  u=k/8;turn=Slerp([0,1],R.concatenate([R.identity(),rotation]))([u])[0].as_matrix();ratio=1+(factor-1)*u;target=(poses[k]-pivot)@(turn*ratio).T+pivot+shift*u;poses[k]=poses[k]*fixed_weight+target*(1-fixed_weight);normposes[k]=normposes[k]*fixed_weight+(normposes[k]@turn.T)*(1-fixed_weight);normposes[k]/=np.linalg.norm(normposes[k],axis=1)[:,None]
count=len(poses[0]);v['position$0']=dm.make_array([dm.Vector3(p.tolist()) for p in poses[0]],dm.Vector3);v['normal$0']=dm.make_array([dm.Vector3(n.tolist()) for n in normposes[0]],dm.Vector3);v['texcoord$0']=dm.make_array([dm.Vector2(list(p)) for p in uv],dm.Vector2)
for a in ('position$0','normal$0','texcoord$0'):v[a+'Indices']=dm.make_array(list(range(count)),int)
v['jointCount']=4;indices=[];weights=[]
for row in skin:
 items=list(row.items());indices.extend([items[i][0] if i<len(items) else 0 for i in range(4)]);weights.extend([items[i][1] if i<len(items) else 0. for i in range(4)])
v['blendindices$0']=dm.make_array(indices,int);v['blendweights$0']=dm.make_array(weights,float)
for a in ('tangent$0','tangent$0Indices'):
 if a in v:del v[a]
if 'tangent$0' in v['vertexFormat']:v['vertexFormat'].remove('tangent$0')
sets=[]
for i,mat in enumerate(['models/invoker_rem/invoker_kid_book.vmat','models/invoker_rem/case_straps22.vmat','models/invoker_rem/case_buckles22.vmat']):
 fs=book.add_element('book24_'+str(i),'DmeFaceSet');mt=book.add_element(mat,'DmeMaterial');mt['mtlName']=mat;fs['material']=mt;fs['faces']=dm.make_array(faces[i],int);sets.append(fs)
mesh['faceSets']=dm.make_array(sets,dm.Element);deltas=[];controls=[];morphnames=[]
for i in range(8):
 name=f'iv_book_open_{i+1:02}';morphnames.append(name);delta=book.add_element(name,'DmeVertexDeltaData');delta['vertexFormat']=dm.make_array(['position$0','normal$0'],str)
 for kind,values in [('position$0',poses[i+1]-poses[i]),('normal$0',normposes[i+1]-normposes[i])]:
  selected=np.flatnonzero(np.linalg.norm(values,axis=1)>1e-7);delta[kind]=dm.make_array([dm.Vector3(values[j].tolist()) for j in selected],dm.Vector3);delta[kind+'Indices']=dm.make_array(selected.tolist(),int)
 deltas.append(delta);control=book.add_element(name,'DmeCombinationInputControl');control['rawControlNames']=dm.make_array([name],str);control['stereo']=False;control['eyelid']=False;control['flexMax']=1.;control['flexMin']=0.;control['wrinkleScales']=dm.make_array([0.],float);controls.append(control)
mesh['deltaStates']=dm.make_array(deltas,dm.Element);mesh['deltaStateWeights']=dm.make_array([dm.Vector2([0.,0.]) for _ in deltas],dm.Vector2);mesh['deltaStateWeightsLagged']=dm.make_array([dm.Vector2([0.,0.]) for _ in deltas],dm.Vector2)
op=book.add_element('book_opening_controls','DmeCombinationOperator');op['controls']=dm.make_array(controls,dm.Element);op['controlValues']=dm.make_array([dm.Vector3([0.,0.,.5]) for _ in controls],dm.Vector3);op['controlValuesLagged']=dm.make_array([dm.Vector3([0.,0.,.5]) for _ in controls],dm.Vector3);op['usesLaggedValues']=False;op['dominators']=dm.make_array([],dm.Element);op['targets']=dm.make_array([mesh],dm.Element);book.root['combinationOperator']=op
target=CONTENT/plan['native_case_dmx'];target.parent.mkdir(parents=True,exist_ok=True);book.write(str(target),'binary',9)
np.savez_compressed(ROOT/'reports/v24_book_authored_poses.npz',positions=np.array(poses),normals=np.array(normposes))
report={'source':'Original Persona idle_rare_2_book','source_frames':[57,75],'source_rate_hz':30,'source_root_travel_removed':True,'morphs':morphnames,'incremental_morphs':True,'uniform_book_scale':scale,'vertices':count,'triangles':[len(f)//4 for f in faces],'closure_belts_unfasten_at_seam':True,'hand_contact_skin_preserved':True,'opening_duration_seconds':.6,'source_to_native_matrix':F.tolist()};(ROOT/'config/v24_book_opening.json').write_text(json.dumps(report,indent=2));print('AUTHORED',count,'book/strap vertices;',len(morphnames),'original-motion increments')
