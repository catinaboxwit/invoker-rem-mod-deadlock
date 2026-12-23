"""Separate and support the short cape layer; soften its torso-facing top curl."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds,euler

old=json.loads((ROOT/'config/runtime_v69_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.72-detached-short-layer',base='staging/v69_compiled',payload='staging/v72_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_shortlayer72'),game=str(sdk/'game/citadel_addons/invoker_rem_shortlayer72'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True)
d=dm.load(str(source/old['hero_dmx']));d.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');joints,parents=hierarchy(model);world=worlds(joints,parents);names=[j.name for j in model['jointList']]
mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='PersonaCape60_Main');parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];inner=np.array(parts[0]['ids']);outer=np.r_[parts[1]['ids'],parts[2]['ids']];original=np.array(mesh['currentState']['position$0'])
basis_original=original.copy();basis_top=original[inner,2].max()
# Bake the accepted idle silhouette into the new spine-supported bind space.
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
g=Gltf(ROOT/'assets/compiled_review/v69_garments.gltf');gp=next(x for x in g.primitives if x['material']=='persona_cape60');skeleton=json.loads((ROOT/'reports/v69_model.json').read_text())['m_modelSkeleton'];root=skeleton['m_boneName'].index('root_motion');frame=bind_world(skeleton)[root]@np.linalg.inv(g.rest[g.names['root_motion']]);units=np.eye(4);units[:3,:3]*=.0254;to_gltf=np.linalg.inv(frame)@units;to_source=np.linalg.inv(to_gltf);pose=g.worlds('weapon_stand_idle',0);palette={g.nodes[j]['name']:pose[j]@gp['bind'][k] for k,j in enumerate(gp['joints'])};support=palette['spine_3'];v=mesh['currentState'];ids=np.array(v['blendindices$0']).reshape(-1,4);ws=np.array(v['blendweights$0']).reshape(-1,4);normal_bind={}
for i in inner:
 motion=sum(float(w)*palette[names[int(j)]] for j,w in zip(ids[i],ws[i]) if w>1e-9);h=to_source@np.linalg.inv(support)@motion@to_gltf;original[i]=(h@np.r_[original[i],1])[:3];normal_bind[int(i)]=np.linalg.inv(h[:3,:3]).T
top=original[inner,2].max();top_x=original[inner][original[inner,2]>top-.005/.0254,0].mean()-.08/.0254


def fitted(points):
 out=points.copy();out[:,0]-=.08/.0254;depth=(basis_top-basis_original[inner,2])*.0254;t=np.clip((depth-.015)/.055,0,1);w=.75*(1-t*t*(3-2*t));plane=top_x+(points[:,2]-top)*np.tan(np.deg2rad(25))
 out[:,0]=(1-w)*out[:,0]+w*plane
 return out

prepared=fitted(original[inner]);distance,index=cKDTree(original[outer,1:]*.0254).query(prepared[:,1:]*.0254);overlap=distance<.05
extra=max(0.,float(np.max(prepared[overlap,0]-original[outer[index[overlap]],0]+.025/.0254))) if overlap.any() else 0.
prepared[:,0]-=extra

def clone(element,cache=None):
 cache={} if cache is None else cache
 if element is None:return None
 if element in cache:return cache[element]
 result=d.add_element(element.name,element.type);cache[element]=result
 for key,value in element.items():
  if isinstance(value,dm.Element):result[key]=clone(value,cache)
  elif isinstance(value,dm._ElementArray):result[key]=dm.make_array([clone(x,cache) for x in value],dm.Element)
  elif isinstance(value,dm._Array):result[key]=dm.make_array(list(value),value.type)
  else:result[key]=value
 return result

short=clone(mesh);short.name='DetachedShort72';sv=short['currentState'];points=np.array(sv['position$0']);points[inner]=prepared;sv['position$0']=dm.make_array([dm.Vector3(x.tolist()) for x in points],dm.Vector3)
# Keep a thin original thickness; the top flattening never fully collapses X.
eps=.0001;jac=np.empty((len(inner),3,3))
for axis in range(3):
 delta=np.zeros(3);delta[axis]=eps;jac[:,:,axis]=(fitted(original[inner]+delta)-fitted(original[inner]-delta))/(2*eps)
matrices={int(i):np.linalg.inv(j).T for i,j in zip(inner,jac)};pi=np.array(sv['position$0Indices']);ni=np.array(sv['normal$0Indices']);normals=np.array(sv['normal$0']);out=[]
for i,n in zip(pi,ni):
 normal=matrices[int(i)]@normal_bind[int(i)]@normals[n] if int(i) in matrices else normals[n];normal/=np.linalg.norm(normal);out.append(dm.Vector3(normal.tolist()))
sv['normal$0']=dm.make_array(out,dm.Vector3);sv['normal$0Indices']=dm.make_array(list(range(len(out))),int)
ids=np.array(sv['blendindices$0']).reshape(-1,4);weights=np.array(sv['blendweights$0']).reshape(-1,4);ids[inner]=0;weights[inner]=0;ids[inner,0]=names.index('spine_3');weights[inner,0]=1
sv['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);sv['blendweights$0']=dm.make_array(weights.flatten().tolist(),float)
selected=set(inner.tolist());counts=[]
for target,keep_short in [(mesh,False),(short,True)]:
 total=0
 for fs in target['faceSets']:
  result=[];face=[]
  for corner in fs['faces']:
   if corner>=0:face.append(int(corner));continue
   if face and all(int(pi[i]) in selected for i in face)==keep_short:result.extend(face+[-1]);total+=1
   face=[]
  fs['faces']=dm.make_array(result,int)
 counts.append(total)
assert counts==[552,472],counts
dag=d.add_element('DetachedShort72','DmeDag');dag['transform']=d.add_element('DetachedShort72','DmeTransform');dag['transform']['position']=dm.Vector3([0.,0.,0.]);dag['transform']['orientation']=dm.Quaternion([0.,0.,0.,1.]);dag['shape']=short;dag['visible']=True;dag['children']=dm.make_array([],dm.Element);model['children'].append(dag);model['jointList'].append(dag)
for state in model['baseStates']:
 t=d.add_element('DetachedShort72','DmeTransform');t['position']=dm.Vector3([0.,0.,0.]);t['orientation']=dm.Quaternion([0.,0.,0.,1.]);state['transforms'].append(t)
d.write(str(content/p['hero_dmx']),'binary',9)
# The retained inner proxy output is no longer used to skin this rigid short mesh.
# Fit the depth barriers to its new surface, mounted on the same torso frame.
path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text);guard_ids=[]
for n in walk(doc):
 if n.get('_class')=='ClothShapeBox' and n.get('name','').startswith('inner64_barrier_'):guard_ids.append(n)
for side in ('l','r'):
 rows=[n for n in guard_ids if f'_{side}_' in n['name']];pts=prepared[prepared[:,1]>=0] if side=='l' else prepared[prepared[:,1]<0];zmin,zmax=pts[:,2].min(),pts[:,2].max()
 for segment,n in enumerate(sorted(rows,key=lambda n:n['name'])):
  lo=zmax-(segment+1)*(zmax-zmin)/3;hi=zmax-segment*(zmax-zmin)/3;patch=pts[(pts[:,2]>=lo)&(pts[:,2]<=hi)];assert len(patch)>3
  basis=np.array([[0.,0.,-1.],[1.,0.,0.],[0.,-1.,0.]]);center=patch.mean(0);center[0]=patch[:,0].min()-.02/.0254;frame=np.eye(4);frame[:3,:3]=basis;frame[:3,3]=center;local=np.linalg.inv(world['spine_3'])@frame;n['parent_bone']='spine_3';n['origin']=local[:3,3].tolist();n['angles']=euler(Rotation.from_matrix(local[:3,:3]).as_quat());extent=np.ptp((patch-patch.mean(0))@basis,axis=0)+np.array([.05,.04,0])/.0254;extent[2]=.06/.0254;n['dimensions']=extent.tolist()
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n')
shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v72_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build72';out.mkdir(exist_ok=True)
(out/'authoring.json').write_text(json.dumps({'base_build':69,'reverts70':True,'separate_short_mesh':'DetachedShort72','short_triangles':472,'long_triangles':552,'initial_short_outward_m':.08,'extra_layer_clearance_translation_m':extra*.0254,'nearest_projected_vertex_margin_m':.025,'top_smoothing_preserves_25_percent_depth_variation':True,'top_smoothing_limited_to_original_upper70mm':True,'short_mesh_all_spine3_supported':True,'short_idle_shape_baked_before_rebind':True,'long_geometry_and_physics_preserved69':True,'short_mesh_uses_no_dynamic_inner_weights':True,'layer_barriers_follow_spine3':True,'native_game_tested':False},indent=2))
print('AUTHORED72 detached short mesh; fixed torso support; top smoothed; extra layer offset m',extra*.0254)
