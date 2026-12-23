"""One deformation for each cape shell pair; ribbons ride that same surface."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import trimesh
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm
from cloth_pose46 import Gltf
from cape_goal51 import apply_goals
from garment_surface49 import ray_hits
old=json.loads((ROOT/'config/runtime_v54_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.55-shared-cape-ribbons',base='staging/v54_compiled',payload='staging/v55_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_shared55'),game=str(sdk/'game/citadel_addons/invoker_rem_shared55'),hero_dmx='models/invoker_rem/shared55/body_shared.dmx',compile_sources=[old['hero_model']]);src=Path(old['content']);out=Path(p['content']);out.mkdir(parents=True,exist_ok=True);text=(src/old['hero_model']).read_text();doc=parse_kv3(text)
for node in walk(doc):
 for val in node.values():
  if isinstance(val,str) and len(val)<240 and (src/val).is_file():
   f=out/val;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/val,f)
d=dm.load(str(src/old['hero_dmx']));d.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];lookup={n:i for i,n in enumerate(names)};cm=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Cape');v=cm['currentState'];bi=np.array(v['blendindices$0']).reshape(-1,4);bw=np.array(v['blendweights$0']).reshape(-1,4);surface=json.loads((ROOT/'config/v49_cape_surface.json').read_text());layers=json.loads((ROOT/'config/v51_layers.json').read_text());centers=np.array(surface['surface_centers_source']);labels=np.array([layers['surface_component_labels'][n] for n in surface['surface_bones']]);pairs=[];masters={}
for label in (3,4):
 ids=np.flatnonzero(labels==label);distance,near=cKDTree(centers[ids]).query(centers[ids],k=2)
 for i,j in enumerate(near[:,1]):
  if j<=i:continue
  assert near[j,1]==i;aa,bb=surface['surface_bones'][ids[i]],surface['surface_bones'][ids[j]];pairs.append([aa,bb]);masters[aa]=aa;masters[bb]=aa
assert len(pairs)==140 and len(masters)==280
oldbi=bi.copy()
for i in range(len(bi)):
 for k,j in enumerate(bi[i]):
  if bw[i,k]>0 and names[j] in masters:bi[i,k]=lookup[masters[names[j]]]
v['blendindices$0']=dm.make_array(bi.flatten().tolist(),int)
# Fit ribbons to the current posed surface and use its own blend weights.
# No opposing dynamic colliders, independent tail rotations or springs.
g=Gltf(ROOT/'assets/compiled_review/v53_garments.gltf');sk=json.loads((ROOT/'reports/v53_model.json').read_text())['m_modelSkeleton'];world=apply_goals(g,sk,g.worlds('weapon_stand_idle',0),json.loads((ROOT/'config/v49_cape_frame.json').read_text())['frames']);gp=next(q for q in g.primitives if q['material']=='invoker_kid_cape');table={g.nodes[j]['name']:i for i,j in enumerate(gp['joints'])}
def matrix(ids,weights):return sum(float(w)*(world[gp['joints'][table[names[int(j)]]]]@gp['bind'][table[names[int(j)]]]) for j,w in zip(ids,weights) if w>0)
rawtog=lambda pts:np.asarray(pts)[:,[0,2,1]]*np.array([1,1,-1])*.0254
cp=rawtog(v['position$0']);posed=np.array([(matrix(ids,ws)@np.r_[pt,1])[:3] for pt,ids,ws in zip(cp,bi,bw)]);pi=np.array(v['position$0Indices']);faces=np.array(cm['faceSets'][0]['faces']).reshape(-1,4)[:,:3];faces=pi[faces];selectedfaces=np.array([f for f in faces if all(names[int(bi[i,np.argmax(bw[i])])].startswith('iv_cape_surface49_') for i in f)]);triangles=posed[selectedfaces];proxy=trimesh.Trimesh(posed,selectedfaces,process=False);shoulder=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Shoulder');sv=shoulder['currentState'];sp=rawtog(sv['position$0']);si=np.array(sv['blendindices$0']).reshape(-1,4);sw=np.array(sv['blendweights$0']).reshape(-1,4);ribbon=json.loads((ROOT/'config/v53_cape.json').read_text())['ribbon_source_ids'];points=np.array([(matrix(si[i],sw[i])@np.r_[sp[i],1])[:3] for i in ribbon]);closest,dist,tid=trimesh.proximity.closest_point_naive(proxy,points);origins=points.copy();origins[:,2]=posed[:,2].max()+.1;hits=ray_hits(points,origins,np.tile([0.,0.,-1.],(len(points),1)),triangles);maxshift=0.;bindings={}
# Include the short blue shoulder flaps as well as the long simulated cape.
# They were absent from the earlier outer-panel-only clearance proxy.
spi=np.array(sv['position$0Indices']);sf=np.concatenate([np.array(fs['faces']).reshape(-1,4)[:,:3] for fs in shoulder['faceSets']]);sf=spi[sf];sf=np.array([f for f in sf if not any(int(i) in set(ribbon) for i in f)]);sposed=np.array([(matrix(ids,ws)@np.r_[pt,1])[:3] for pt,ids,ws in zip(sp,si,sw)]);allpos=np.vstack((posed,sposed));allids=np.vstack((bi,si));allws=np.vstack((bw,sw));selectedfaces=np.vstack((selectedfaces,sf+len(posed)));triangles=allpos[selectedfaces];proxy=trimesh.Trimesh(allpos,selectedfaces,process=False);closest,dist,tid=trimesh.proximity.closest_point_naive(proxy,points);origins=points.copy();origins[:,2]=allpos[:,2].max()+.1;hits=ray_hits(points,origins,np.tile([0.,0.,-1.],(len(points),1)),triangles)
end_follow={}
for label in (3,4):
 candidates=[]
 for bone in set(masters.values()):
  if layers['surface_component_labels'][bone]!=label:continue
  vids=np.flatnonzero(bi[:,0]==lookup[bone]);point=posed[vids].mean(0);score=8*(point[1]-float(points[:,1].min()))**2+point[0]**2;candidates.append((score,bone))
 end_follow[lookup[min(candidates)[1]]]=.5
for k,i in enumerate(ribbon):
 point=points[k].copy();hit,face,bary=hits[k]
 if hit is None:
  face=int(tid[k]);bary=trimesh.triangles.points_to_barycentric(triangles[[face]],closest[[k]])[0];surfacepoint=closest[k]
 else:surfacepoint=origins[k]+np.array([0.,0.,-hit])
 blend=float(np.clip((.73-sp[i,1])/.13,0,1));point[2]=min(point[2],float(surfacepoint[2])-.035*blend)
 # A single smooth lower bend: never hop between unrelated cape triangles.
 # Upper ribbon follows the same torso support as the short blue flaps.
 follow=float(np.clip((.60-sp[i,1])/.27,0,1));follow=follow*follow*(3-2*follow)
 weights={j:w*follow for j,w in end_follow.items()};weights[lookup['spine_3']]=1-follow
 row=sorted(((j,w) for j,w in weights.items() if w>1e-8),key=lambda x:-x[1])[:4];total=sum(w for j,w in row);nj=np.array([j for j,w in row]+[0]*(4-len(row)));nw=np.array([w/total for j,w in row]+[0.]*(4-len(row)));local=(np.linalg.inv(matrix(nj,nw))@np.r_[point,1])[:3];maxshift=max(maxshift,float(np.linalg.norm(point-points[k])));sp[i]=local;si[i]=nj;sw[i]=nw;bindings[str(i)]={'bones':[names[j] for j in nj],'weights':nw.tolist(),'blend':blend}
sv['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in sp[:,[0,2,1]]*np.array([1,-1,1])/.0254],dm.Vector3);sv['blendindices$0']=dm.make_array(si.flatten().tolist(),int);sv['blendweights$0']=dm.make_array(sw.flatten().tolist(),float)
root=doc['rootNode']['children'];soft=next(n for n in root if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children'];removed=[n['name'] for n in cloth if n.get('name','').startswith(('ribbon53_','layer51_center'))];cloth[:]=[n for n in cloth if n.get('name') not in removed]
for n in walk(soft):
 if n.get('_class')=='ClothNode' and n.get('cloth_node_root_bone','').startswith('iv_cape_surface49_') and not n.get('is_static_node'):
  n['stray_radius']=min(n.get('stray_radius',12.),3.);n['goal_strength']=max(n.get('goal_strength',0),.30)
 if n.get('_class')=='ClothSpring' and n.get('name','').startswith('cape_surface49_bend_'):
  n['min_length']*=.95/.85
 if n.get('_class')=='ClothChain' and n.get('name')=='dota_rear_bow':
  for row in n['chain']['joints']:row.update(simulate=False,allow_rotation=False,goal_strength=1.,stray_radius=0.,extrude_sides=0,extrude_radius=0.,end_effector=0.,collision_radius=0.)
(out/p['hero_dmx']).parent.mkdir(parents=True,exist_ok=True);d.write(str(out/p['hero_dmx']),'binary',9);next(n for n in next(n for n in root if n['_class']=='RenderMeshList')['children'] if n.get('filename')==old['hero_dmx'])['filename']=p['hero_dmx'];raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(out/p['hero_model']).write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v55_plan.json').write_text(json.dumps(p,indent=2));report={'shell_pairs':pairs,'master_map':masters,'ribbon_bindings':bindings,'ribbon_world_refit_max_m':maxshift,'removed_reciprocal_guards':removed,'ribbon_chain_no_longer_independently_simulated':True,'cape_source_positions_unchanged':True};(ROOT/'config/v55_shared_layers.json').write_text(json.dumps(report,indent=2));print('AUTHORED55',len(pairs),'shared shell pairs;',len(removed),'feedback guards removed; max ribbon shift',maxshift)
