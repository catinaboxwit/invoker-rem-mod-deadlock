"""Fit actual reference strap components to the native-bound closed tome."""
import importlib.util,json,math
from pathlib import Path
import numpy as np
from runtime_common import ROOT
plan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v21_plan.json').read_text());CONTENT=Path(plan['content'])
spec=importlib.util.spec_from_file_location('dm_straps22',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
ref=dm.load(str(ROOT/'assets/v18_reference/rem_relaxation/source/familiar_wip_pillow4.dmx'));rm=next(e for e in ref.elements if e.type=='DmeMesh');rv=rm['currentState'];rmodel=next(e for e in ref.elements if e.type=='DmeModel');joint_names=[j.name for j in rmodel['jointList']];p0=joint_names.index('pillow_0')
survey=json.loads((ROOT/'reports/v22_case_components.json').read_text());components=survey['components'];center=np.array(survey['center']);axes=np.array(survey['axes'])
positions=np.array([list(rv['position$0'][i]) for i in rv['position$0Indices']]);project=(positions-center)@axes.T
normals=np.array([list(rv['normal$0'][i]) for i in rv['normal$0Indices']])@axes.T;uvs=np.array([list(rv['texcoord$0'][i]) for i in rv['texcoord$0Indices']])
weights=[]
for i in range(len(positions)):weights.append(sum(w for j,w in zip(rv['blendindices$0'][i*4:i*4+4],rv['blendweights$0'][i*4:i*4+4]) if j==p0))
triangles=[]
for fs in rm['faceSets']:
 t=[]
 for i in fs['faces']:
  if i==-1:assert len(t)==3;triangles.append(t);t=[]
  else:t.append(int(i))
# The connected-component analysis identifies the full held strap, two long
# closure belts and their actual buckle/pin geometry, not the suitcase shell.
held=components[1];belts=[components[2],components[3]];hardware=[components[i] for i in (7,8,11,12)]
assert held['p0_vertices']>0 and all(c['max'][0]-c['min'][0]<3 for c in belts)
book=dm.load(str(Path(old['content'])/old['native_case_dmx']));bm=next(e for e in book.elements if e.type=='DmeMesh');bv=bm['currentState'];bmodel=next(e for e in book.elements if e.type=='DmeModel');bn=[j.name for j in bmodel['jointList']];P0=bn.index('pillow_0');P1=bn.index('pillow_1')
# The existing authored tome shell occupies the first 192 vertices. Its old
# 224-triangle grip fragment is removed in favour of the full reference strap.
body_count=192;vp=np.array([list(v) for v in bv['position$0'][:body_count]]);canonical=(vp-center)@axes.T;lo=canonical.min(0);hi=canonical.max(0);book_mid=(lo+hi)/2
vertices=[v.copy() for v in canonical];ns=[np.array(list(n))@axes.T for n in bv['normal$0'][:body_count]];tex=[list(t) for t in bv['texcoord$0'][:body_count]];skin=[{P1:1.} for _ in vertices];faces=[[],[],[]]
for fs in bm['faceSets']:
 t=[]
 for i in fs['faces']:
  if i==-1:
   if all(j<body_count for j in t):faces[0].extend(t+[-1])
   t=[]
  else:t.append(int(i))
assert len(faces[0])==112*4
def section(station):
 segs=[]
 for faceid in components[0]['face_ids']:
  p=project[triangles[faceid]];hits=[]
  for a,b in zip(p,np.roll(p,-1,axis=0)):
   if (a[0]-station)*(b[0]-station)<0:hits.append((a+(b-a)*((station-a[0])/(b[0]-a[0])))[1:])
  if len(hits)==2 and np.linalg.norm(hits[1]-hits[0])>1e-5:segs.append(hits)
 segs=np.asarray(segs);assert len(segs)>10
 mid=(segs.reshape(-1,2).min(0)+segs.reshape(-1,2).max(0))/2;half=(segs.reshape(-1,2).max(0)-segs.reshape(-1,2).min(0))/2
 return segs,mid,half
sections=[section(c['center'][0]) for c in belts]
def fit_wrap(p,n,index):
 segs,mid,half=sections[index];a=segs[:,0,:];delta=segs[:,1,:]-a
 t=np.clip(np.sum((p[1:]-a)*delta,axis=1)/np.sum(delta*delta,axis=1),0,1);q=a+t[:,None]*delta;k=np.argmin(np.sum((q-p[1:])**2,axis=1));surface=q[k]
 old_normal=np.array([-delta[k,1],delta[k,0]]);old_normal/=np.linalg.norm(old_normal)
 if np.dot(old_normal,surface-mid)<0:old_normal=-old_normal
 distance=np.dot(p[1:]-surface,old_normal);direction=(surface-mid)/half;axis=int(np.argmax(np.abs(direction)));direction/=np.max(np.abs(direction))
 new_normal=np.zeros(2);new_normal[axis]=1 if direction[axis]>0 else -1
 fitted=book_mid[1:]+direction*(hi[1:]-lo[1:])/2+new_normal*max(.035,float(distance)+.08)
 angle=math.atan2(new_normal[1],new_normal[0])-math.atan2(old_normal[1],old_normal[0]);c,s=math.cos(angle),math.sin(angle)
 normal=np.array([n[0],c*n[1]-s*n[2],s*n[1]+c*n[2]]);normal/=np.linalg.norm(normal)
 return np.array([p[0],*fitted]),normal
records=[]
for component,role in [(held,'held_strap')]+[(c,'closure_belt') for c in belts]+[(c,'buckle') for c in hardware]:
 material=2 if role=='buckle' else 1;start=len(vertices);cache={}
 for i in component['vertex_ids']:
  p=project[i].copy();n=normals[i].copy();w=float(weights[i]) if role=='held_strap' else 0.
  if role=='held_strap':
   # Preserve the hand-contact vertices exactly. Only the book-side depth
   # adapts to the thinner tome; the native carry weights stay on p0/p1.
   scale=1.-(1.-.61)*(1.-w);p[2]=book_mid[2]+(p[2]-book_mid[2])*scale;n[2]/=scale;n/=np.linalg.norm(n)
  else:
   station=int(np.argmin([abs(component['center'][0]-c['center'][0]) for c in belts]));p,n=fit_wrap(p,n,station)
  cache[i]=(p,n)
 for fid in component['face_ids']:
  face=[]
  for i in triangles[fid]:
   p,n=cache[i];face.append(len(vertices));vertices.append(p);ns.append(n);tex.append(uvs[i]);w=float(weights[i]) if role=='held_strap' else 0.
   skin.append({P0:w,P1:1.-w} if .00001<w<.99999 else {P0 if w>=.99999 else P1:1.})
  faces[material].extend(face+[-1])
 records.append({'source_component':component['id'],'role':role,'source_vertices':component['vertices'],'triangles':len(component['face_ids']),'output_vertex_start':start,'output_vertex_count':len(vertices)-start})
materials=['models/invoker_rem/invoker_kid_book.vmat','models/invoker_rem/case_straps22.vmat','models/invoker_rem/case_buckles22.vmat']
def write_mesh(doc,mesh,origin,basis,loose=False):
 v=mesh['currentState'];count=len(vertices)
 v['position$0']=dm.make_array([dm.Vector3([float(x) for x in origin+p@basis]) for p in vertices],dm.Vector3)
 v['normal$0']=dm.make_array([dm.Vector3([float(x) for x in n@basis]) for n in ns],dm.Vector3)
 v['texcoord$0']=dm.make_array([dm.Vector2([float(x) for x in uv]) for uv in tex],dm.Vector2)
 for key in ('position$0','normal$0','texcoord$0'):v[key+'Indices']=dm.make_array(list(range(count)),int)
 v['jointCount']=4;indices=[];values=[]
 for row in skin:
  pairs=[(0,1.)] if loose else list(row.items());indices.extend([j for j,w in pairs]+[0]*(4-len(pairs)));values.extend([w for j,w in pairs]+[0.]*(4-len(pairs)))
 v['blendindices$0']=dm.make_array(indices,int);v['blendweights$0']=dm.make_array(values,float)
 sets=[]
 for i,(name,array) in enumerate(zip(materials,faces)):
  fs=doc.add_element('book22_faces_'+str(i),'DmeFaceSet');mat=doc.add_element('book22_mat_'+str(i),'DmeMaterial');mat['mtlName']=name;fs['material']=mat;fs['faces']=dm.make_array(array,int);sets.append(fs)
 mesh['faceSets']=dm.make_array(sets,dm.Element)
 for key in ('tangent$0','tangent$0Indices'):
  if key in v:del v[key]
 if 'tangent$0' in v['vertexFormat']:v['vertexFormat'].remove('tangent$0')
write_mesh(book,bm,center,axes);target=CONTENT/plan['native_case_dmx'];target.parent.mkdir(parents=True,exist_ok=True);book.write(str(target),'binary',9)
loose=dm.load(str(Path(old['content'])/old['loose_book_dmx']));lm=next(e for e in loose.elements if e.type=='DmeMesh')
# Reuse exactly the detached prop's established native orientation/placement.
reference_loose=dm.load(str(ROOT/'assets/v18_reference/rem_relaxation/loose/familiar_pillow_unnamed_1.dmx'));lv=next(e for e in reference_loose.elements if e.type=='DmeMesh')['currentState'];lp=np.array([list(lv['position$0'][j]) for j in lv['position$0Indices']]);lc=lp.mean(0);_,_,la=np.linalg.svd(lp-lc,full_matrices=False)
if np.linalg.det(la)<0:la[2]*=-1
write_mesh(loose,lm,lc,la,True);loose.write(str(CONTENT/plan['loose_book_dmx']),'binary',9)
report={'reference':'Rem & Relaxation','reference_source':'assets/v18_reference/rem_relaxation/source/familiar_wip_pillow4.dmx','components':records,
 'full_held_strap_extracted':True,'closure_belts_extracted':2,'buckle_and_pin_components':4,'leather_color_linear':[.085,.032,.012],
 'body_vertices_preserved':body_count,'body_triangles_preserved':112,'strap_and_hardware_triangles':sum(len(f)//4 for f in faces[1:]),
 'native_binding_preserved':True,'held_hand_contact_vertices_preserved':True,'closure_belts_fit_rectangular_tome_surface':True,'detached_prop_updated':True}
(ROOT/'config/v22_book_straps.json').write_text(json.dumps(report,indent=2));print('AUTHORED full held strap, two closure belts and buckles; triangles',sum(len(f)//4 for f in faces))
