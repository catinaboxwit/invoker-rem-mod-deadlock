"""Ribbon layer guards and geometry-consistent cape shading; source52 base."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm
from cloth_pose46 import Gltf
from garment_frames47 import bind_world,native_pose_bank
from cape_goal51 import apply_goals

old=json.loads((ROOT/'config/runtime_v52_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.53-ribbon-cape-shading',base='staging/v52_compiled',payload='staging/v53_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_cape53'),game=str(sdk/'game/citadel_addons/invoker_rem_cape53'),hero_dmx='models/invoker_rem/cape53/body_ribbons.dmx');src=Path(old['content']);out=Path(p['content']);out.mkdir(parents=True,exist_ok=True);text=(src/old['hero_model']).read_text();doc=parse_kv3(text)
for n in walk(doc):
 for value in n.values():
  if isinstance(value,str) and len(value)<240 and (src/value).is_file():
   target=out/value;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/value,target)
d=dm.load(str(src/old['hero_dmx']));d.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];mesh=lambda name:next(e for e in d.elements if e.type=='DmeMesh' and e.name==name)
g=Gltf(ROOT/'assets/compiled_review/v52_garments.gltf');sk=json.loads((ROOT/'reports/v52_model.json').read_text())['m_modelSkeleton'];world=apply_goals(g,sk,g.worlds('weapon_stand_idle',0),json.loads((ROOT/'config/v49_cape_frame.json').read_text())['frames']);native=native_pose_bank(g,sk,world);rest=bind_world(sk);a=rest[sk['m_boneName'].index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);cape=next(q for q in g.primitives if q['material']=='invoker_kid_cape');table={g.nodes[j]['name']:i for i,j in enumerate(cape['joints'])}
raw_to_g=lambda points:np.asarray(points)[:,[0,2,1]]*np.array([1,1,-1])*.0254
def skin_matrix(ids,weights):return sum(float(w)*(world[cape['joints'][table[names[int(j)]]]]@cape['bind'][table[names[int(j)]]]) for j,w in zip(ids,weights) if w>0)
# Locate source ribbon IDs on the unchanged pre-fit source topology.
p48=json.loads((ROOT/'config/runtime_v48_plan.json').read_text());d48=dm.load(str(Path(p48['content'])/p48['hero_dmx']));oldshoulder=next(e for e in d48.elements if e.type=='DmeMesh' and e.name=='Invoker_Shoulder');ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');rc=next(q for q in ref.primitives if q['material']=='invoker_kid_cape');components=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());labels=np.full(len(rc['positions']),-1)
for ci,c in enumerate(components):labels[c['ids']]=ci
dist,idx=cKDTree(rc['positions']).query(raw_to_g(oldshoulder['currentState']['position$0']));selected=np.flatnonzero(np.isin(labels[idx],[11,12])&(dist<2e-5));shoulder=mesh('Invoker_Shoulder');v=shoulder['currentState'];pos=raw_to_g(v['position$0']);ids=np.array(v['blendindices$0']).reshape(-1,4);weights=np.array(v['blendweights$0']).reshape(-1,4);deltas=[]
for i in selected:
 matrix=skin_matrix(ids[i],weights[i]);pt=(matrix@np.r_[pos[i],1])[:3];offset=.012*float(np.clip((.72-pos[i,1])/.15,0,1));pt[2]-=offset;pos[i]=(np.linalg.inv(matrix)@np.r_[pt,1])[:3];deltas.append(offset)
v['position$0']=dm.make_array([dm.Vector3(x.tolist()) for x in pos[:,[0,2,1]]*np.array([1,-1,1])/.0254],dm.Vector3)
# Recompute split normals from current geometry while preserving each authored
# normal-index seam. Do not average across the lining/front hard edges.
normal_report={}
for m in (mesh('Invoker_Cape'),shoulder):
 v=m['currentState'];pos=np.array(v['position$0']);pi=np.array(v['position$0Indices']);ni=np.array(v['normal$0Indices']);oldnorm=np.array(v['normal$0']);acc=np.zeros_like(oldnorm);triangles=np.concatenate([np.array(fs['faces']).reshape(-1,4)[:,:3] for fs in m['faceSets']]);ts=pos[pi[triangles]];face=np.cross(ts[:,1]-ts[:,0],ts[:,2]-ts[:,0]);unit=face/np.maximum(1e-12,np.linalg.norm(face,axis=1))[:,None];oldface=oldnorm[ni[triangles]].mean(1);oldface/=np.maximum(1e-12,np.linalg.norm(oldface,axis=1))[:,None]
 # DMX has separate normal indices for smooth corners too. Reusing just those
 # indices would flatten every triangle. Recover the smooth fan from shared
 # positions AND the authored normal direction, preserving true hard edges.
 from collections import defaultdict
 fans=defaultdict(list)
 for fi,tri in enumerate(triangles):
  for corner in tri:fans[tuple(np.round(pos[pi[corner]],5))].append((int(corner),fi))
 sums=np.zeros_like(oldnorm);counts=np.zeros(len(oldnorm))
 for fan in fans.values():
  for corner,fi in fan:
   normal=oldnorm[ni[corner]];near=[otherface for othercorner,otherface in fan if float(oldnorm[ni[othercorner]]@normal)>.95];value=face[near].sum(0);length=np.linalg.norm(value)
   if length>1e-9:sums[ni[corner]]+=value/length;counts[ni[corner]]+=1
 new=oldnorm.copy();valid=np.linalg.norm(sums,axis=1)>1e-9;new[valid]=sums[valid]/np.linalg.norm(sums[valid],axis=1)[:,None]
 # Folded narrow junction faces need their own valid tangent frame. Keep
 # their correction local rather than faceting the entire smoothed fan.
 nf=new[ni[triangles]].mean(1);bad=np.flatnonzero(np.sum(unit*nf,axis=1)<0)
 for fi in bad:
  for corner in triangles[fi]:new[ni[corner]]=unit[fi]
 v['normal$0']=dm.make_array([dm.Vector3(q.tolist()) for q in new],dm.Vector3);nf=new[ni[triangles]].mean(1);nf/=np.maximum(1e-12,np.linalg.norm(nf,axis=1))[:,None];normal_report[m.name]={'faces':len(triangles),'opposed_face_normals_before':int(np.sum(np.sum(unit*oldface,axis=1)<0)),'opposed_face_normals_after':int(np.sum(np.sum(unit*nf,axis=1)<0)),'local_junction_corner_corrections':len(bad),'authored_smooth_fans_recovered':True}
root=doc['rootNode']['children'];soft=next(n for n in root if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children'];stable=[]
for n in walk(soft):
 if n.get('_class')=='ClothNode' and n.get('cloth_node_root_bone','').startswith('iv_cape_surface49_'):
  # Position simulation still bends the fabric. Independent per-point frames
  # must not roll the two skins through one another or flip the normal map.
  n['allow_rotation']=False;n['transform_alignment']=1
  for key in ('node_base_x0','node_base_x1','node_base_y0','node_base_y1'):n[key]=''
  stable.append(n['cloth_node_root_bone'])
 if n.get('_class')=='ClothChain' and n.get('name')=='dota_rear_bow':
  for i,row in enumerate(n['chain']['joints']):
   if i:row.update(goal_strength=.30,stray_radius=(.028 if i==1 else .045)/.0254,drag=.40,collision_radius=.30)
guards=[]
# Parent guards to existing cape controls. Compile on layer0, then stage these
# particular guards onto unused native mask16, visible exclusively to ribbons.
for bone in stable:
 mi=sk['m_boneName'].index(bone);point=(np.linalg.inv(a)@np.r_[native[mi,:3,3],1])[:3]
 if not (.32<point[1]<.76 and abs(point[0])<.145):continue
 # The volume is under the fabric; its backmost face is 8 mm above the cape.
 radius=.032;center=point+np.array([0,0,radius-.008]);local=(np.linalg.inv(native[mi])@a@np.r_[center,1])[:3]/.0254
 n={'_class':'ClothShapeCapsule','name':'ribbon53_'+bone,'parent_bone':bone,'point0':local.tolist(),'point1':(local+np.array([0,0,.0001])).tolist(),'radius0':radius/.0254,'radius1':radius/.0254,'cloth_collision_layer0':True,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':False,'inverted_collision':False,'planarize':False,'bounciness':0.};cloth.append(n);guards.append(n)
assert len(guards)>10,len(guards)
(out/p['hero_dmx']).parent.mkdir(parents=True,exist_ok=True);d.write(str(out/p['hero_dmx']),'binary',9);render=next(n for n in root if n['_class']=='RenderMeshList')['children'];next(n for n in render if n.get('filename')==old['hero_dmx'])['filename']=p['hero_dmx'];raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(out/p['hero_model']).write_text(raw);p['compile_sources']=[p['hero_model']];shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v53_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v53_cape.json').write_text(json.dumps({'ribbon_source_ids':selected.tolist(),'ribbon_outward_max_m':max(deltas),'guard_count':len(guards),'guards':guards,'ribbon_collision_mask':16,'translation_simulated_cape_controls':stable,'normal_rebuild':normal_report,'native_game_tested':False},indent=2));print('AUTHORED53',len(selected),'ribbon vertices;',len(guards),'ribbon-only guards;',normal_report)
