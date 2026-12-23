"""Surface-fit closure bands with independent cover-edge tuck controls."""
import copy,json,math,struct
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import minimize,LinearConstraint
from runtime_common import ROOT,parse_kv3,serialize
from v23_native import dm,R
def token(name):
 b=name.lower().encode();h=0x31415926^len(b);m=0x5bd1e995;i=0
 while i+4<=len(b):
  k=struct.unpack_from('<I',b,i)[0];k=k*m&0xffffffff;k^=k>>24;k=k*m&0xffffffff;h=(h*m&0xffffffff)^k;i+=4
 if i<len(b):h=((h^int.from_bytes(b[i:],'little'))*m)&0xffffffff
 h^=h>>13;h=h*m&0xffffffff;return h^(h>>15)
def unit(v):return v/max(np.linalg.norm(v),1e-12)
def matrix(v):
 m=np.eye(4);m[:3,:3]=R.from_quat(v[4:8]).as_matrix();m[:3,3]=np.array(v[:3])*.0254;return m
p=json.loads((ROOT/'config/runtime_v36_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v35_plan.json').read_text());content=Path(p['content']);doc=dm.load(str(Path(old['content'])/old['native_case_dmx']));doc.allow_random_ids=True;mesh=next(e for e in doc.elements if e.type=='DmeMesh');v=mesh['currentState'];model=next(e for e in doc.elements if e.type=='DmeModel');jnames=[j.name for j in model['jointList']];position=np.array([list(a) for a in v['position$0']]);normals=np.array([list(a) for a in v['normal$0']]);uv=np.array([list(a) for a in v['texcoord$0']]);skin=[{jnames[j]:float(w) for j,w in zip(v['blendindices$0'][i*4:i*4+4],v['blendweights$0'][i*4:i*4+4]) if w>0} for i in range(len(position))]
survey=json.loads((ROOT/'reports/v22_case_components.json').read_text());axes=np.array(survey['axes']);center=np.array(survey['center']);canonical=(position-center)@axes.T;B=np.array(json.loads((ROOT/'config/v27_skeletal_book.json').read_text())['compiled_book_bind_conversion']);inverseB=np.linalg.inv(B)
text=(Path(old['content'])/old['hero_model']).read_text();md=parse_kv3(text);nodes=md['rootNode']['children'];cs=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];driver=next(n for n in cs if n.get('m_name')=='persona_book_skeletal_open27');original_driver=copy.deepcopy(driver);bookmap=json.loads((ROOT/'config/v27_skeletal_book.json').read_text())['mapping'];order=list(bookmap.values())
# Insert half-step poses on the existing position/log-rotation curves. They
# provide closer exterior-fit keys without changing the original book path.
inputs=driver['m_inputList'];pv=np.array([s['m_inputValue'] for s in inputs]);basisinv=np.linalg.inv(np.linalg.norm(pv[:,None]-pv[None,:],axis=2));sv=np.array([s['m_outputTransformList'] for s in inputs]);quats=sv[:,:,4:8].copy();middle=next(i for i,s in enumerate(inputs) if s['m_inputValue'][2]==44.);quats*=np.where(np.sum(quats*quats[middle],axis=2)<0,-1.,1.)[:,:,None];ql=np.linalg.norm(quats[:,:,:3],axis=2);rv=quats[:,:,:3]*np.divide(2*np.arctan2(ql,quats[:,:,3]),ql,out=np.zeros_like(ql),where=ql>1e-8)[:,:,None];dense=[]
for clock in [0.,20.,*np.linspace(40,48,17)]:
 input_at=pv[0].copy();input_at[2]=float(clock);weights_at=basisinv@np.linalg.norm(pv-input_at,axis=1);positions_at=np.einsum('s,sni->ni',weights_at,sv[:,:,:3]);rotations_at=R.from_rotvec(np.einsum('s,sni->ni',weights_at,rv)/weights_at.sum()).as_quat();row=copy.deepcopy(inputs[0]);row['m_inputValue']=input_at.tolist();row['m_outputTransformList']=[[p[0],p[1],p[2],1.,*r] for p,r in zip(positions_at,rotations_at)];dense.append(row)
driver['m_inputList']=dense;baseframes=[[matrix(x) for x in s['m_outputTransformList']] for s in dense]
def triangles(face):
 out=[];poly=[]
 for i in face['faces']:
  if i<0:
   for j in range(1,len(poly)-1):out.append([poly[0],poly[j],poly[j+1]])
   poly=[]
  else:poly.append(int(i))
 return out
coretri=np.array(triangles(mesh['faceSets'][0]));core=canonical[:1792];tree=cKDTree(core);qmin,qmax=core.min(0),core.max(0);mid=(qmin+qmax)/2
triangles3=core[coretri];ab=triangles3[:,1,:2]-triangles3[:,0,:2];ac=triangles3[:,2,:2]-triangles3[:,0,:2];det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0];valid=np.abs(det)>1e-8;safe=np.where(valid,det,1.)
def surface(x,y,side):
 d=np.array([x,y])-triangles3[:,0,:2];b=(d[:,0]*ac[:,1]-d[:,1]*ac[:,0])/safe;c=(ab[:,0]*d[:,1]-ab[:,1]*d[:,0])/safe;a=1-b-c;ok=valid&(a>=-1e-6)&(b>=-1e-6)&(c>=-1e-6);z=a*triangles3[:,0,2]+b*triangles3[:,1,2]+c*triangles3[:,2,2];ids=np.flatnonzero(ok);assert len(ids),(x,y,side);i=ids[np.argmax(z[ids]*side)];row={}
 for vertex,weight in zip(coretri[i],(a[i],b[i],c[i])):
  for n,w in skin[int(vertex)].items():row[n]=row.get(n,0.)+float(weight)*w
 row={n:w for n,w in sorted(row.items(),key=lambda v:-v[1])[:4] if w>1e-8};total=sum(row.values());return float(z[i]),{n:w/total for n,w in row.items()}
positions=[];normaldata=[];tex=[];weights=[];faces=[[],[],[]]
def append_old(i):
 out=len(positions);positions.append(position[i].copy());normaldata.append(normals[i].copy());tex.append(uv[i].copy());weights.append(skin[i].copy());return out
for tri in coretri:faces[0].extend([append_old(int(i)) for i in tri]+[-1])
# Retain the native hand-contact loop, including its actual carry weights.
held=0
for tri in triangles(mesh['faceSets'][1]):
 if any(any(n in ('pillow_0','pillow_1') for n in skin[i]) for i in tri):faces[1].extend([append_old(i) for i in tri]+[-1]);held+=1
newbones=[];details=[];pillow=next(j for j in model['jointList'] if j.name=='pillow_1');newoutputs=[[] for _ in driver['m_inputList']]
boundcore=(np.c_[position[:1792]*.0254,np.ones(1792)]@B.T)[:,:3];posed_cores=[]
for ff in baseframes:
 result=np.zeros_like(boundcore)
 for n in order:
  ww=np.array([row.get(n,0.) for row in skin[:1792]]);m=ff[order.index(n)];result+=(boundcore@m[:3,:3].T+m[:3,3])*ww[:,None]
 posed_cores.append(result[coretri])
def outside_shift(point,normal,widthaxis,tris,clearance=.004):
 e1=tris[:,1]-tris[:,0];e2=tris[:,2]-tris[:,0];pv=np.cross(normal,e2);det=np.einsum('ij,ij->i',e1,pv);good=np.abs(det)>1e-10;inv=np.where(good,1/np.where(good,det,1),0.);hits=[]
 for offset in ((-.5,0.,.5) if np.linalg.norm(widthaxis)>1e-12 else (0.,)):
  tv=point+widthaxis*offset-tris[:,0];u=np.einsum('ij,ij->i',tv,pv)*inv;qv=np.cross(tv,e1);vv=qv@normal*inv;t=np.einsum('ij,ij->i',e2,qv)*inv;mask=good&(u>=-1e-6)&(vv>=-1e-6)&(u+vv<=1+1e-6)
  if mask.any():hits.append(float(t[mask].max()))
 return max(hits)+clearance if hits else 0.
def bone(name,transforms):
 t=doc.add_element(name,'DmeTransform');t['position']=dm.Vector3([0.,0.,0.]);t['orientation']=dm.Quaternion([0.,0.,0.,1.]);j=doc.add_element(name,'DmeJoint');j['transform']=t;j['children']=dm.make_array([],dm.Element);pillow['children'].append(j);model['jointList'].append(j);jnames.append(name)
 for state in model['baseStates']:
  bt=doc.add_element(name,'DmeTransform');bt['position']=t['position'];bt['orientation']=t['orientation'];state['transforms'].append(bt)
 for out,trans in zip(newoutputs,transforms):out.append([*(trans[:3,3]/.0254).tolist(),1.,*R.from_matrix(trans[:3,:3]).as_quat().tolist()])
 newbones.append(name)
def section(tris,x):
 out=[]
 for tri in tris:
  points=core[tri];hits=[]
  for a,b in zip(points,np.roll(points,-1,axis=0)):
   if (a[0]-x)*(b[0]-x)<0:hits.append((a+(b-a)*((x-a[0])/(b[0]-a[0])))[1:])
  if len(hits)==2:out.append(hits)
 return np.array(out)
def ray(segments,y):
 hits=[]
 for a,b in segments:
  if (a[0]-y)*(b[0]-y)<=0 and abs(b[0]-a[0])>1e-8:hits.append(float(a[1]+(b[1]-a[1])*(y-a[0])/(b[0]-a[0])))
 return sorted(set(round(h,6) for h in hits))
def bezier(points,t):return (1-t)**3*points[0]+3*(1-t)**2*t*points[1]+3*(1-t)*t*t*points[2]+t**3*points[3]
width=.78;thickness=.035;gap=.12;curve_steps=5
for belt,x in enumerate([mid[0]-.235*(qmax[0]-qmin[0]),mid[0]+.235*(qmax[0]-qmin[0])]):
 for side,cover in [(-1,'iv_book27_page_r'),(1,'iv_book27_page_l')]:
  chosen=[tri for tri in coretri if sum(skin[int(i)].get(cover,0) for i in tri)/3>.65];segments=section(chosen,x);assert len(segments)>8
  whole=section(coretri,x);ymin=float(whole[:,:,0].min())+.08;ymax=float(segments[:,:,0].max())-.08;ys=np.linspace(ymin+.55,ymax-.55,64)
  def outer(y):
   hits=ray(whole,float(y));assert hits,(belt,side,y)
   return (max(hits) if side>0 else min(hits))+side*gap
  main=[np.array([x,y,outer(y)]) for y in ys];ends=[]
  for edge,sign,start in [(ymin,-1,main[0]),(ymax,1,main[-1])]:
   hits=ray(segments,edge-sign*.5);zout=outer(edge-sign*.5)-side*gap;near=[z for z in hits if .05<side*(zout-z)<1.2];zinner=(min(near) if side>0 else max(near)) if near else zout-side*.3;targetz=zinner-side*gap
   ends.append((edge,sign,start,zout,targetz))
  paths=[]
  for sample in driver['m_inputList']:
   u=float(np.clip((sample['m_inputValue'][2]-40)/8,0,1));ease=u*u*(3-2*u);curves=[]
   for edge,sign,start,zout,targetz in ends:
    late=float(np.clip((u-.65)/.35,0,1));late=late*late*(3-2*late);tipy=edge+sign*(.12*(1-late)-.45*late);tipz=(mid[2]+side*.05)*(1-ease)+targetz*ease;bulge=math.sin(math.pi*u)*.65
    controls=[start,np.array([x,edge+sign*(.80+bulge),zout+side*gap]),np.array([x,edge+sign*(.80+bulge),(zout+side*gap)*(1-ease)+targetz*ease]),np.array([x,tipy,tipz])];curves.append([bezier(controls,t) for t in np.linspace(0,1,curve_steps+1)][1:])
   paths.append(list(reversed(curves[0]))+main+curves[1])
  for path in paths:path[:curve_steps]=[a.copy() for a in paths[0][:curve_steps]]
  basepath=paths[0];station_bones=[];frames=[]
  for path in paths:
   frames.append([np.column_stack([np.array([side,0.,0.]),unit(path[min(i+1,len(path)-1)]-path[max(i-1,0)]),unit(np.cross([side,0.,0.],path[min(i+1,len(path)-1)]-path[max(i-1,0)]))]) for i in range(len(path))])
  fractions=np.array([0.,.06,.12,.16,.19,.22,.25,.35,.6,.8,1.]);maincontrols=[];main_transforms=[];maximum_correction=0.
  for ci,fraction in enumerate(fractions):
   y=float(ys[0]+fraction*(ys[-1]-ys[0]));z,row=surface(x,y,side);point=np.array([x,y,z+side*gap]);sourcepoint=(B@np.r_[(center+point@axes)*.0254,1])[:3];transforms=[]
   for k,ff in enumerate(baseframes):
    baseline=sum((ff[order.index(n)]*w for n,w in row.items()),np.zeros((4,4)));baseline[3]=[0,0,0,1];uu,ss,vv=np.linalg.svd(baseline[:3,:3]);rotation=uu@vv;posed=(baseline@np.r_[sourcepoint,1])[:3];normal=unit(ff[order.index(cover)][:3,:3]@B[:3,:3]@(axes.T@np.array([0.,0.,side])));widthaxis=rotation@B[:3,:3]@axes.T[:,0]*width*.0254;correction=outside_shift(posed,normal,widthaxis,posed_cores[k]);maximum_correction=max(maximum_correction,abs(correction));m=np.eye(4);m[:3,:3]=rotation;m[:3,3]=posed+normal*correction-rotation@sourcepoint;transforms.append(m)
   name=f'iv_band36_{belt}_{"l" if side>0 else "r"}_{ci:02}';main_transforms.append(transforms);maincontrols.append(name)
  # Bound the actual inner ribbon corners between control points as well as
  # the control centers. Minimum-norm translations keep the bands close.
  for k,ff in enumerate(baseframes):
   normal=unit(ff[order.index(cover)][:3,:3]@B[:3,:3]@(axes.T@np.array([0.,0.,side])));constraints=[];required=[]
   for y in ys:
    u=float((y-ys[0])/(ys[-1]-ys[0]));lo=int(np.clip(np.searchsorted(fractions,u,side='right')-1,0,len(fractions)-2));alpha=(u-fractions[lo])/(fractions[lo+1]-fractions[lo]);A=np.zeros(len(fractions));A[lo]=1-alpha;A[lo+1]=alpha;delta=main_transforms[lo][k]*(1-alpha)+main_transforms[lo+1][k]*alpha
    for a in (-1,1):
     xx=x+side*a*width/2;z,_=surface(xx,y,side);q=np.array([xx,y,z+side*(gap-thickness/2)]);bound=(B@np.r_[(center+q@axes)*.0254,1])[:3];current=(delta@np.r_[bound,1])[:3];need=outside_shift(current,normal,np.zeros(3),posed_cores[k],.0025);constraints.append(A);required.append(need)
   A=np.array(constraints);required=np.array(required);start=np.full(len(fractions),max(0.,float(required.max())));sol=minimize(lambda value:.5*np.dot(value,value),start,jac=lambda value:value,constraints=[LinearConstraint(A,required,np.inf)],bounds=[(0,None)]*len(fractions),method='SLSQP',options={'ftol':1e-12,'maxiter':200});assert sol.success and np.min(A@sol.x-required)>-1e-7,(belt,side,k,sol.message)
   for ci,shift in enumerate(sol.x):main_transforms[ci][k][:3,3]+=normal*shift
   maximum_correction=max(maximum_correction,float(sol.x.max()))
  for name,transforms in zip(maincontrols,main_transforms):bone(name,transforms)
  for i,point in enumerate(basepath):
   if curve_steps<=i<curve_steps+len(main):station_bones.append(cover);continue
   name=f'iv_strap36_{belt}_{"l" if side>0 else "r"}_{i:02}';deltas=[];M0=np.eye(4);M0[:3,:3]=axes.T@frames[0][i];M0[:3,3]=(center+point@axes)*.0254
   for j,path in enumerate(paths):
    M=np.eye(4);M[:3,:3]=axes.T@frames[j][i];M[:3,3]=(center+path[i]@axes)*.0254;E=M@np.linalg.inv(M0);owner='iv_book27_root' if i<curve_steps else cover;deltas.append(baseframes[j][order.index(owner)]@B@E@inverseB)
   bone(name,deltas);station_bones.append(name)
  # Four broad/narrow faces form a closed leather ribbon, with small end caps.
  def vertex(i,a,b,normal):
   f=frames[0][i];q=basepath[i]+f[:,0]*a*width/2+f[:,2]*b*thickness/2;row={station_bones[i]:1.}
   if curve_steps<=i<curve_steps+len(main):
    z,_=surface(q[0],q[1],side);q[2]=z+side*(gap+b*thickness/2);u=(basepath[i][1]-ys[0])/(ys[-1]-ys[0]);lo=int(np.clip(np.searchsorted(fractions,u,side='right')-1,0,len(fractions)-2));t=float((u-fractions[lo])/(fractions[lo+1]-fractions[lo]));row={maincontrols[lo]:1-t,maincontrols[lo+1]:t}
   idx=len(positions);positions.append(center+q@axes);normaldata.append(normal@axes);tex.append(np.array([(.5+a*.5)*.8,.1+i*.035]));weights.append(row);return idx
  for i in range(len(basepath)-1):
   for corners in [[(-1,1),(1,1)],[(1,1),(1,-1)],[(1,-1),(-1,-1)],[(-1,-1),(-1,1)]]:
    ids=[]
    for index,(a,b) in [(i,corners[0]),(i,corners[1]),(i+1,corners[1]),(i+1,corners[0])]:
     normal=frames[0][index][:,2]*corners[0][1] if corners[0][1]==corners[1][1] else frames[0][index][:,0]*corners[0][0];ids.append(vertex(index,a,b,normal))
    faces[1].extend([ids[0],ids[1],ids[2],-1,ids[0],ids[2],ids[3],-1])
  details.append({'belt':belt,'cover':cover,'station_x':float(x),'y_edges':[float(ymin),float(ymax)],'tuck_targets':[float(a[-1]) for a in ends],'closed_centerline_canonical':[a.tolist() for a in basepath],'opening_centerlines_canonical':[[v.tolist() for v in row] for row in paths],'station_bones':station_bones,'exterior_surface_controls':maincontrols,'maximum_exterior_surface_correction_m':maximum_correction})
  if side>0:
   # Two compact brass keepers sit on the exterior cover, away from the pages.
   yy=ymax-2.;zz=outer(yy)+thickness+.10
   for offset,half in [([-.49,0,0],[.07,.42,.04]),([.49,0,0],[.07,.42,.04]),([0,-.42,0],[.49,.07,.04]),([0,.42,0],[.49,.07,.04])]:
    c=np.array([x,yy,zz])+offset;half=np.array(half)
    for axis in range(3):
     other=[j for j in range(3) if j!=axis]
     for sign in (-1,1):
      ids=[];normal=np.zeros(3);normal[axis]=sign
      for a,b in [(-1,-1),(-1,1),(1,1),(1,-1)]:
       point=c.copy();point[axis]+=sign*half[axis];point[other[0]]+=a*half[other[0]];point[other[1]]+=b*half[other[1]];ids.append(len(positions));positions.append(center+point@axes);normaldata.append(normal@axes);tex.append(np.array([.5,.5]));weights.append({cover:1.})
      faces[2].extend([ids[0],ids[1],ids[2],-1,ids[0],ids[2],ids[3],-1])
count=len(positions);v['position$0']=dm.make_array([dm.Vector3(a.tolist()) for a in positions],dm.Vector3);v['normal$0']=dm.make_array([dm.Vector3(a.tolist()) for a in normaldata],dm.Vector3);v['texcoord$0']=dm.make_array([dm.Vector2(a.tolist()) for a in tex],dm.Vector2)
for a in ('position$0','normal$0','texcoord$0'):v[a+'Indices']=dm.make_array(list(range(count)),int)
v['jointCount']=4;v['blendindices$0']=dm.make_array([jnames.index(n) if k<len(row) else 0 for row in weights for k,n in enumerate(list(row)+['']*(4-len(row)))],int);v['blendweights$0']=dm.make_array([list(row.values())[k] if k<len(row) else 0. for row in weights for k in range(4)],float)
for i,fs in enumerate(mesh['faceSets']):fs['faces']=dm.make_array(faces[i],int)
for k in ('tangent$0','tangent$0Indices'):
 if k in v:del v[k]
if 'tangent$0' in v['vertexFormat']:v['vertexFormat'].remove('tangent$0')
outpath='models/invoker_rem/reading36/book_fitted_straps.dmx';out=content/outpath;out.parent.mkdir(parents=True,exist_ok=True);doc.write(str(out),'binary',9);next(n for n in nodes if n['_class']=='RenderMeshList')['children'][-1]['filename']=outpath;p['native_case_dmx']=outpath
where=cs.index(driver)
for name in newbones:
 cs.insert(where,{'_class':'AnimConstraintParent','name':name+'_closed','children':[{'_class':'AnimConstraintSlave','parent_bone':name,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'pillow_1','weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]}]});where+=1;driver['m_slaves'].append({'m_nBoneHash':token(name),'m_flWeight':1.,'m_qBaseOrientation':[0.,0.,0.,1.],'m_vBasePosition':[0.,0.,0.]})
for item,extra in zip(driver['m_inputList'],newoutputs):item['m_outputTransformList'].extend(extra)
# Source's log-space rotation average aligns signs to the first sample. Use
# the middle opening pose as that reference so the right cover's 180-degree
# crossing cannot send it (or its straps) backwards between keys.
middle=next(i for i,s in enumerate(driver['m_inputList']) if s['m_inputValue'][2]==44.)
driver['m_inputList'].insert(0,driver['m_inputList'].pop(middle))
out=text.splitlines()[0]+'\n'+serialize(md)+'\n';out=__import__('re').sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out);(content/p['hero_model']).write_text(out);(ROOT/'config/runtime_v36_plan.json').write_text(json.dumps(p,indent=2));bookcfg=json.loads((ROOT/'config/v34_skeletal_book.json').read_text());bookcfg['mapping'].update({n:n for n in newbones});bookcfg['constraint']=driver;(ROOT/'config/v36_skeletal_book.json').write_text(json.dumps(bookcfg,indent=2));(ROOT/'config/v36_straps.json').write_text(json.dumps({'new_fold_controls':newbones,'closed_surface_gap_source':gap,'leather_width_source':width,'leather_thickness_source':thickness,'native_hand_loop_triangles_preserved':held,'bands':details,'original_book_source_surface_unchanged':True,'exterior_brass_keepers':2},indent=2));print('AUTHORED',len(newbones),'fold controls;',count,'vertices;',held,'hand-loop triangles retained')
