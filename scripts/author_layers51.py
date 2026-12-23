"""Build 51: layer-specific cape guards and extracted hanging belt ends."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds,transform
from cloth_pose46 import Gltf
from garment_frames47 import bind_world,native_pose_bank
from cape_goal49 import apply_goals
from garment_surface49 import ray_hits
old=json.loads((ROOT/'config/runtime_v50_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.51-cape-layers-belt-ends',base='staging/v50_compiled',payload='staging/v51_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_layers51'),game=str(sdk/'game/citadel_addons/invoker_rem_layers51'),hero_dmx='models/invoker_rem/layers51/body_layers.dmx',belt_dmx='models/invoker_rem/layers51/belt_complete.dmx');src=Path(old['content']);content=Path(p['content']);content.mkdir(parents=True,exist_ok=True);text=(src/old['hero_model']).read_text();doc=parse_kv3(text)
for n in walk(doc):
 for val in n.values():
  if isinstance(val,str) and len(val)<240 and (src/val).is_file():
   out=content/val;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/val,out)
body=dm.load(str(src/old['hero_dmx']));belt=dm.load(str(src/old['belt_dmx']));body.allow_random_ids=True;belt.allow_random_ids=True
model=next(e for e in body.elements if e.type=='DmeModel');bm=next(e for e in belt.elements if e.type=='DmeModel');jointlist=list(model['jointList']);names=[j.name for j in jointlist];lookup={n:i for i,n in enumerate(names)};bnames=[j.name for j in bm['jointList']];bl={n:i for i,n in enumerate(bnames)}
mesh=lambda d,n:next(e for e in d.elements if e.type=='DmeMesh' and e.name==n)
g=Gltf(ROOT/'assets/compiled_review/v50_garments.gltf');ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');cape=next(q for q in g.primitives if q['material']=='invoker_kid_cape');oc=next(q for q in ref.primitives if q['material']=='invoker_kid_cape');components=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());labels=np.full(len(oc['positions']),-1)
for ci,c in enumerate(components):labels[c['ids']]=ci
reference_world=g.worlds('weapon_stand_idle',0);frames=json.loads((ROOT/'config/v49_cape_frame.json').read_text())['frames'];reference_world=apply_goals(g,json.loads((ROOT/'reports/v50_model.json').read_text())['m_modelSkeleton'],reference_world,frames);skeleton=json.loads((ROOT/'reports/v50_model.json').read_text())['m_modelSkeleton'];native=native_pose_bank(g,skeleton,reference_world);native_names=skeleton['m_boneName'];restnative=bind_world(skeleton)
raw_to_g=lambda x:np.array(x)[:,[0,2,1]]*np.array([1,1,-1])*.0254
def matrix(part,row,world=reference_world):
 jnames=[g.nodes[j]['name'] for j in part['joints']];table={n:i for i,n in enumerate(jnames)};return sum(w*(world[part['joints'][table[n]]]@part['bind'][table[n]]) for n,w in row)
waist=[('pelvis',.4),('spine_0',.6)];wm=matrix(cape,waist);invwm=np.linalg.inv(wm)
# Extract both disconnected hanging leather sections, including their trim.
shoulder=mesh(body,'Invoker_Shoulder');v=shoulder['currentState'];gp=raw_to_g(v['position$0']);oldtree=cKDTree(oc['positions']);dist,idx=oldtree.query(gp);select=np.isin(labels[idx],[9,10])&(dist<2e-5);pi=np.array(v['position$0Indices']);sourcefaces=np.array(shoulder['faceSets'][0]['faces']).reshape(-1,4);take=np.all(select[pi[sourcefaces[:,:3]]],axis=1);assert take.sum()>150
selectedfaces=sourcefaces[take];shoulder['faceSets'][0]['faces']=dm.make_array(sourcefaces[~take].flatten().tolist(),int);used=np.unique(pi[selectedfaces[:,:3]]);remap={int(n):i for i,n in enumerate(used)}
# Preserve the end's original silhouette and seat it on the new waist field.
oldids=np.array(v['blendindices$0']).reshape(-1,4);oldws=np.array(v['blendweights$0']).reshape(-1,4);worldend=[]
for i in used:
 row=[(names[j],float(w)) for j,w in zip(oldids[i],oldws[i]) if w>0];worldend.append((matrix(cape,row)@np.r_[gp[i],1])[:3])
worldend=np.array(worldend);localend=(invwm@np.c_[worldend,np.ones(len(worldend))].T).T[:,:3]
# Fit a front-facing envelope in belt coordinates across actual moving poses.
bodyparts=[q for q in g.primitives if q['material']=='invoker_kid_body'];shape=bodyparts[0];push=np.zeros(len(used));testposes=[]
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','ability_stand_cast','out_of_combat_stand_idle'):
 anim=g.anim[clip];end=max(float(g.acc(s['input'])[-1,0]) for s in anim['samplers'])
 for t in np.linspace(0,end,3):
  w=g.worlds(clip,t);m=matrix(cape,waist,w);pts=g.pose(shape,w);local=(np.linalg.inv(m)@np.c_[pts,np.ones(len(pts))].T).T[:,:3];triangles=local[shape['faces']];origins=localend.copy();origins[:,2]=local[:,2].min()-.1;directions=np.tile([0.,0.,1.],(len(used),1));hits=ray_hits(localend,origins,directions,triangles)
  for i,(hit,face,bary) in enumerate(hits):
   if hit is not None:push[i]=max(push[i],origins[i,2]+hit+.008+.014*float(np.clip((.44-worldend[i,1])/.15,0,1))-localend[i,2])
  testposes.append([clip,float(t)])
# Smooth the clearance adjustment along the accessory to avoid sharp points.
triindices=np.array([[remap[int(j)] for j in pi[tri[:3]]] for tri in selectedfaces]);adj=[set() for i in used]
for tri in triindices:
 for a,b in zip(tri,np.roll(tri,-1)):adj[a].add(b);adj[b].add(a)
for iteration in range(5):push=np.maximum(push,np.array([np.mean([push[j] for j in near]) if near else push[i] for i,near in enumerate(adj)]))
localend[:,2]+=push
new= belt.add_element('Hanging_Leather_Ends51','DmeVertexData');new['vertexFormat']=dm.make_array(['position$0','texcoord$0','blendweights$0','blendindices$0','normal$0'],str);new.name='bind';new['flipVCoordinates']=True;new['jointCount']=4;raw=localend[:,[0,2,1]]*np.array([1,-1,1])/.0254;new['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in raw],dm.Vector3);corners=selectedfaces[:,:3].flatten();new['position$0Indices']=dm.make_array(triindices.flatten().tolist(),int)
for field,kind in [('texcoord$0',dm.Vector2),('normal$0',dm.Vector3)]:
 array=np.array(v[field])[np.array(v[field+'Indices'])[corners]];new[field]=dm.make_array([kind(q.tolist()) for q in array],kind);new[field+'Indices']=dm.make_array(list(range(len(corners))),int)
new['blendindices$0']=dm.make_array([j for i in used for j in [bl['pelvis'],bl['spine_0'],0,0]],int);new['blendweights$0']=dm.make_array([w for i in used for w in [.4,.6,0.,0.]],float)
fs=belt.add_element('Hanging_Leather_Ends51_faces','DmeFaceSet');mat=belt.add_element('Belt_End51_Material','DmeMaterial');mat['mtlName']=shoulder['faceSets'][0]['material']['mtlName'];fs['material']=mat;fs['faces']=dm.make_array([q for i in range(len(selectedfaces)) for q in [3*i,3*i+1,3*i+2,-1]],int);obj=belt.add_element('Hanging_Leather_Ends51','DmeMesh');obj['visible']=True;obj['bindState']=new;obj['currentState']=new;obj['baseStates']=dm.make_array([new],dm.Element);obj['faceSets']=dm.make_array([fs],dm.Element);obj['deltaStates']=dm.make_array([],dm.Element)
for key in ('deltaStateWeights','deltaStateWeightsLagged'):obj[key]=dm.make_array([],dm.Vector2)
dag=belt.add_element('Hanging_Leather_Ends51','DmeDag');ot=next(e for e in body.elements if e.type=='DmeDag' and e.get('shape')==shoulder)['transform'];nt=belt.add_element('Belt_End51_Transform','DmeTransform');nt['position']=dm.Vector3(list(ot['position']));nt['orientation']=dm.Quaternion(list(ot['orientation']));dag['transform']=nt;dag['shape']=obj;dag['children']=dm.make_array([],dm.Element);bm['children'].append(dag)
# Tuck the panel roots below and inside the shoulder drape, moving their
# rest controls together with the render vertices (no inverse-bind stretching).
cm=mesh(body,'Invoker_Cape');cv=cm['currentState'];cpos=np.array(cv['position$0']);cg=raw_to_g(cpos);cids=np.array(cv['blendindices$0']).reshape(-1,4);cws=np.array(cv['blendweights$0']).reshape(-1,4);surface=json.loads((ROOT/'config/v49_cape_surface.json').read_text());centers=np.array(surface['surface_centers_source']);deltas={}
source_component_labels={}
from surface_match47 import match
labelg=Gltf(ROOT/'assets/compiled_review/v48_garments.gltf');labelp=next(q for q in labelg.primitives if q['material']=='invoker_kid_cape');mapping48=match(oc,labelp);labels48=np.full(len(labelp['positions']),-1)
for ci,comp in enumerate(components):labels48[mapping48[comp['ids']]]=ci
dist0,idx0=cKDTree(labelp['positions']).query(cg)
for bone in surface['surface_bones']:
 used0=[i for i in range(len(cg)) if names[int(cids[i,np.argmax(cws[i])])]==bone];votes=labels48[idx0[used0]];votes=votes[np.isin(votes,[3,4])]
 source_component_labels[bone]=int(np.bincount(votes).argmax()) if len(votes) else (3 if centers[surface['surface_bones'].index(bone),1]>=0 else 4)
# Fit the inner panel goals behind the decorative tails in actual animated
# reference space. Project back into bind space with the real neutral-frame
# orientation; a raw source-axis offset does not move along actor-back.
refcp=g.pose(cape,reference_world);ref_labels=labels[oldtree.query(cape['positions'])[1]];inner_ids=np.flatnonzero(np.isin(ref_labels,[11,12]));inner_ref=refcp[inner_ids].copy();inner_ref[:,2]-=.03*np.clip((.72-cape['positions'][inner_ids,1])/.15,0,1);align=restnative[native_names.index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);frame_id=native_names.index('iv_cape_frame49');meshframe=transform(next(e for e in body.elements if e.type=='DmeDag' and e.get('shape')==cm)['transform']);fitshifts={}
for n,point in zip(surface['surface_bones'],centers):
 h=point[2]*.0254;blend=float(np.clip((h-.58)/.15,0,1));x=abs(float(point[1]*.0254));inner=float(np.clip((.23-x)/.10,0,1));lower=float(np.clip((.76-h)/.16,0,1));deltas[n]=np.array([0.,-.032*blend,.030*blend])
 goal=(np.linalg.inv(align)@np.r_[native[native_names.index(n),:3,3],1])[:3];near=inner_ref[abs(inner_ref[:,1]-goal[1])<.07];dx=abs(float(goal[0]-np.mean(inner_ref[:,0])));fade=float(np.clip((.26-dx)/.12,0,1))*float(np.clip((goal[1]-float(inner_ref[:,1].min())+.05)/.10,0,1))*float(np.clip((.65-goal[1])/.10,0,1))
 if h<.58 and len(near):
  dz=max(-.15,min(0.,float(near[:,2].min())-.035-float(goal[2])))*fade;worlddelta=align[:3,:3]@np.array([0.,0.,dz]);binddelta=restnative[frame_id,:3,:3]@np.linalg.inv(native[frame_id,:3,:3])@worlddelta/.0254;rawdelta=np.linalg.inv(meshframe[:3,:3])@binddelta;deltas[n]+=rawdelta[[0,2,1]]*np.array([1,1,-1])*.0254;fitshifts[n]=dz

# Preserve cloth dimensions during layer fitting rather than stretching the
# UV-mapped panels to their new targets.
from relax_cape51 import relax
surface_names=surface['surface_bones'];sindex={n:i for i,n in enumerate(surface_names)};cpi=np.array(cv['position$0Indices']);cfaces=np.array(cm['faceSets'][0]['faces']).reshape(-1,4)[:,:3];vertexgroup={i:sindex[names[int(cids[i,np.argmax(cws[i])])]] for i in range(len(cg)) if names[int(cids[i,np.argmax(cws[i])])] in sindex};edges=set()
for tri in cpi[cfaces]:
 if not all(int(i) in vertexgroup for i in tri):continue
 group=[vertexgroup[int(i)] for i in tri]
 for aa,bb in zip(group,group[1:]+group[:1]):
  if aa!=bb:edges.add(tuple(sorted((aa,bb))))
md=meshframe;targetcenters=centers.copy()
for i,n in enumerate(surface_names):
 delta=deltas[n];rawdelta=delta[[0,2,1]]*np.array([1,-1,1])/.0254;targetcenters[i]+=md[:3,:3]@rawdelta
fixed=centers[:,2]*.0254>.735;fit=np.array([abs(fitshifts.get(n,0))>.002 for n in surface_names]);fitted,dimension_report=relax(centers,targetcenters,edges,fixed,fit)
for i,n in enumerate(surface_names):
 rawdelta=np.linalg.inv(md[:3,:3])@(fitted[i]-centers[i]);deltas[n]=rawdelta[[0,2,1]]*np.array([1,1,-1])*.0254
assert dimension_report['edge_ratio_max']<1.08 and dimension_report['edge_ratio_min']>.92,dimension_report
for i in range(len(cg)):
 n=names[int(cids[i,np.argmax(cws[i])])]
 if n in deltas:cg[i]+=deltas[n]
raw=cg[:,[0,2,1]]*np.array([1,-1,1])/.0254;cv['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in raw],dm.Vector3)
jj,pp=hierarchy(model);base0={t.name:transform(t) for t in model['baseStates'][0]['transforms']};bw=worlds(jj,pp,{n:base0.get(n,transform(j['transform'])) for n,j in jj.items()});mdag=next(e for e in body.elements if e.type=='DmeDag' and e.get('shape')==cm);md=transform(mdag['transform']);newcenters={}
for n,point in zip(surface['surface_bones'],centers):
 delta=deltas[n];rawdelta=np.array([delta[0],-delta[2],delta[1]])/.0254;worlddelta=md[:3,:3]@rawdelta;localdelta=np.linalg.inv(bw[pp[n]])[:3,:3]@worlddelta
 for t in [jj[n]['transform']]+[next(t for t in state['transforms'] if t.name==n) for state in model['baseStates']]:t['position']=dm.Vector3((np.array(t['position'])+localdelta).tolist())
 newcenters[n]=point+worlddelta
# Recalculate authored spring lengths from the moved rest centers.
for node in walk(doc):
 if node.get('_class')=='ClothSpring' and node.get('name','').startswith('cape_surface49_'):
  na,nb=node['cloth_node_0'],node['cloth_node_1'];oldlength=np.linalg.norm(centers[surface['surface_bones'].index(na)]-centers[surface['surface_bones'].index(nb)]);length=np.linalg.norm(newcenters[na]-newcenters[nb]);node['min_length']*=float(length/oldlength);node['max_length']*=float(length/oldlength)
# Upper cape attachments follow the shoulder frame, rather than the separate
# actor-upright frame used to keep the hanging fabric from folding into Rem.
joints,parents=hierarchy(model);base={t.name:transform(t) for t in model['baseStates'][0]['transforms']};bind={n:base.get(n,transform(j['transform'])) for n,j in joints.items()};world=worlds(joints,parents,bind);surface=json.loads((ROOT/'config/v49_cape_surface.json').read_text());reparent=[]
for name,point in zip(surface['surface_bones'],surface['surface_centers_source']):
 if point[2]*.0254<=.58:continue
 j=joints[name];local=np.linalg.inv(world['spine_3'])@world[name]
 from v23_native import euler
 from scipy.spatial.transform import Rotation as R
 constraint={'_class':'AnimConstraintParent','name':'layer51_shoulder_'+name,'children':[{'_class':'AnimConstraintSlave','parent_bone':name,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'spine_3','weight':1.,'relative_origin':local[:3,3].tolist(),'relative_angles':euler(R.from_matrix(local[:3,:3]).as_quat())}]}
 next(n for n in doc['rootNode']['children'] if n['_class']=='AnimConstraintList')['children'].append(constraint)
 reparent.append(name)
# The shoulder drape must not be pulled by the obsolete sparse long-cape rig.
sv=shoulder['currentState'];ids=np.array(sv['blendindices$0']).reshape(-1,4);ws=np.array(sv['blendweights$0']).reshape(-1,4);gp=raw_to_g(sv['position$0']);dist,idx=oldtree.query(gp);mantle=np.flatnonzero((labels[idx]==2)&(dist<2e-5));mantle_changed=0
for i in mantle:
 row={}
 for j,w in zip(ids[i],ws[i]):
  target=lookup['spine_3'] if names[j].startswith('iv_cloth_cape_') else int(j);row[target]=row.get(target,0)+float(w)
 row=sorted(row.items(),key=lambda q:-q[1])[:4];ids[i]=[j for j,w in row]+[0]*(4-len(row));ws[i]=[w for j,w in row]+[0.]*(4-len(row));mantle_changed+=1
sv['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);sv['blendweights$0']=dm.make_array(ws.flatten().tolist(),float)
# Keep the center tails on the visible outer side of the large fabric, with
# an offset fading to zero at their stitched roots. No bone/physics changes.
small_ids=np.flatnonzero(np.isin(labels[idx],[11,12])&(dist<2e-5));sp0=np.array(sv['position$0']);small_offset=[]
for i in small_ids:
 row=[(names[int(j)],float(w)) for j,w in zip(ids[i],ws[i]) if w>0];mat0=matrix(cape,row);point0=(mat0@np.r_[gp[i],1])[:3];offset=.03*float(np.clip((.72-gp[i,1])/.15,0,1));point0[2]-=offset;newpoint=(np.linalg.inv(mat0)@np.r_[point0,1])[:3];sp0[i]=newpoint[[0,2,1]]*np.array([1,-1,1])/.0254;small_offset.append(offset)
sv['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in sp0],dm.Vector3)

# Reserve layer 3 for garment-layer guards; all old non-surface cloth keeps
# its previous collider interactions through its other layers.
root=doc['rootNode']['children'];soft=next(n for n in root if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children']
for n in walk(soft):
 if n.get('_class')=='ClothChain':
  for row in n['chain']['joints']:row['collision_layer_3']=False
  if 'collision_layer_3' in n['chain']['attrs']:n['chain']['attrs']['collision_layer_3']['default']=False
 if n.get('_class')=='ClothNode':
  n['cloth_collision_layer3']=n.get('cloth_node_root_bone','').startswith('iv_cape_surface49_')
  bone=n.get('cloth_node_root_bone','')
  if bone in newcenters:
   pt=newcenters[bone];originalpoint=centers[surface['surface_bones'].index(bone)];x=originalpoint[1]*.0254
   if originalpoint[2]*.0254>.58:
    n['stray_radius']=min(n.get('stray_radius',12.),1.5);n['goal_strength']=max(n.get('goal_strength',0),.6);n['cloth_collision_layer2']=False
   elif abs(x)<.13:n['stray_radius']=min(n.get('stray_radius',12.),.9);n['goal_strength']=max(n.get('goal_strength',0),.3)
 if n.get('_class') in ('ClothShapeBox','ClothShapeCapsule'):n['cloth_collision_layer3']=False
# Native guard spheres follow the shoulder drape and the actual center-tail
# joints. All are one-sided in effect by placing their volume on the other
# side of the intended fabric layer; only cape surface nodes see them.
guards=[];refpoints=g.pose(cape,reference_world);cpidx=cKDTree(np.c_[oc['positions'],oc['uv']*.05]).query(np.c_[cape['positions'],cape['uv']*.05])[1];clabels=labels[cpidx]
def sphere(name,point,parent,radius):
 align=restnative[native_names.index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);nativepoint=align@np.r_[point,1];local=(np.linalg.inv(native[native_names.index(parent)])@nativepoint)[:3]/.0254;n={'_class':'ClothShapeCapsule','name':name,'parent_bone':parent,'point0':local.tolist(),'point1':(local+np.array([0,0,.0001])).tolist(),'radius0':radius/.0254,'radius1':radius/.0254,'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.};cloth.append(n);guards.append(n)
# Use a deterministic sparse cloud over each visible inner strip. Offset
# guards toward the body so the outer cape stays behind those strips.
for ci in (11,12):
 indices=np.flatnonzero(clabels==ci);keys={}
 for i in indices:
  point=refpoints[i];key=tuple(np.round(point/.028).astype(int));keys.setdefault(key,[]).append(i)
 for k,ids0 in enumerate(keys.values()):
  point=np.mean(refpoints[ids0],axis=0);radius=.022;point[2]-=.03*float(np.mean(np.clip((.72-cape['positions'][ids0,1])/.15,0,1)));point[2]+=radius-.008;i=ids0[0];jx=int(cape['ids'][i,np.argmax(cape['weights'][i])]);parent=g.nodes[cape['joints'][jx]]['name'];sphere(f'layer51_center{ci}_{k:02d}',point,parent,radius)
# Shoulder roots remain under the short drape. A row of guards on its outer
# side stops the roots travelling backward through the shoulder rim.
indices=np.flatnonzero(clabels==2);upper=indices[(cape['positions'][indices,1]>.73)&(cape['positions'][indices,1]<.83)];keys={}
for i in upper:keys.setdefault(tuple(np.round(refpoints[i]/.04).astype(int)),[]).append(i)
for k,ids0 in enumerate(keys.values()):
 point=np.mean(refpoints[ids0],axis=0);radius=.026;point[2]-=radius-.006;sphere(f'layer51_shoulder_{k:02d}',point,'spine_3',radius)
for key in (p['hero_dmx'],p['belt_dmx']):(content/key).parent.mkdir(parents=True,exist_ok=True)
body.write(str(content/p['hero_dmx']),'binary',9);belt.write(str(content/p['belt_dmx']),'binary',9)
render=next(n for n in root if n['_class']=='RenderMeshList')['children'];render[0]['filename']=p['hero_dmx'];render[-1]['filename']=p['belt_dmx'];raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(content/p['hero_model']).write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v51_plan.json').write_text(json.dumps(p,indent=2));report={'belt_end_triangles':int(take.sum()),'belt_end_source_positions':len(used),'belt_end_clearance_max_shift_m':float(push.max()),'belt_end_pose_fit_samples':testposes,'upper_cape_constrained_to_shoulder':reparent,'shoulder_drape_vertices_removed_from_sparse_cape_drivers':mantle_changed,'guard_count':len(guards),'guard_layer':8,'guards':guards,'center_tail_layer_offset_max_m':max(small_offset),'center_tail_vertices':len(small_ids),'surface_component_labels':source_component_labels,'cloth_dimension_fit':dimension_report,'center_goal_back_fit_m':fitshifts,'upper_root_tuck_down_m':.032,'upper_root_tuck_forward_m':.030,'surface_rest_centers_source':{n:p.tolist() for n,p in newcenters.items()},'no_new_bones':True};(ROOT/'config/v51_layers.json').write_text(json.dumps(report,indent=2));print('AUTHORED51',len(reparent),'shoulder roots;',len(guards),'layer guards;',int(take.sum()),'belt end triangles; clearance',push.max())
