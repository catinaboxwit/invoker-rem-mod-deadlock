"""Recover original cape proportions with a single uniform torso-mounted fit."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds,euler
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
old=json.loads((ROOT/'config/runtime_v74_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.75-original-cape-proportions',base='staging/v74_compiled',payload='staging/v75_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_original75'),game=str(sdk/'game/citadel_addons/invoker_rem_original75'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True)
structure=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts'];parts=structure['dota_cape']['components'];shoulderparts=structure['dota_shoulder']['components']
original={label:dm.load(str(next((ROOT/'reports/build60/original'/label).glob('*.dmx')))) for label in ('dota_cape','dota_shoulder')};og={label:next(e for e in doc.elements if e.type=='DmeMesh') for label,doc in original.items()}
g=Gltf(ROOT/'assets/compiled_review/v74_garments.gltf');cape=next(x for x in g.primitives if x['material']=='persona_cape60');skeleton=json.loads((ROOT/'reports/v74_model.json').read_text())['m_modelSkeleton'];nativebind=bind_world(skeleton);frame=nativebind[skeleton['m_boneName'].index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);pose=g.worlds('weapon_stand_idle',0);palette={g.nodes[j]['name']:pose[j]@cape['bind'][k] for k,j in enumerate(cape['joints'])};unit=np.eye(4);unit[:3,:3]*=.0254;to_gltf=np.linalg.inv(frame)@unit;native_spine=np.linalg.inv(to_gltf)@palette['spine_3']@to_gltf
# Locate the real compiled crosshatch by its UV chart, not a historical mesh index.
original_shoulder=Gltf(ROOT/'reports/cape_transfer/dota_shoulder.gltf').primitives[0];anchors=[]
for primitive in g.primitives:
 if primitive['material']!='invoker_kid_cape':continue
 distance,index=cKDTree(original_shoulder['uv']).query(primitive['uv']);mask=(distance<.0001)&np.isin(index,shoulderparts[11]['ids'])
 if mask.any():anchors.extend(((frame@np.c_[g.pose(primitive,pose)[mask],np.ones(mask.sum())].T).T[:,:3]/.0254).tolist())
assert len(anchors)>20
target_anchor=np.mean(anchors,axis=0);source_anchor=np.array(og['dota_shoulder']['currentState']['position$0'])[shoulderparts[11]['ids']].mean(0);bind_anchor=(np.linalg.inv(native_spine)@np.r_[target_anchor,1])[:3]
scale=.44;long_fit_offset=np.array([.02,0.,-.06])/.0254;matrix=np.eye(4);matrix[:3,:3]*=scale;matrix[:3,3]=bind_anchor-scale*source_anchor
d=dm.load(str(source/old['hero_dmx']));model=next(e for e in d.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];index={n:i for i,n in enumerate(names)};meshes={e.name:e for e in d.elements if e.type=='DmeMesh'}
bone_map=json.loads((ROOT/'reports/cape_transfer/transfer_blueprint.json').read_text())['bone_mapping']
def mapped(name,mode):
 if mode=='knot':return 'spine_3'
 allowed=('cape_tail_b_',) if mode=='short' else ('cape_tail_a_',) if mode=='long' else ('cape_tail_a_','cape_tail_b_') if mode=='proxy' else ('bow_rear_',)
 return bone_map[name]['target_name'] if name.startswith(allowed) else 'spine_3'
def replace(mesh,raw,raw_names,selected,mode):
 selected=set(map(int,selected));seen=set();ref=raw['currentState'];rawpos=np.array(ref['position$0']);target=(matrix@np.c_[rawpos,np.ones(len(rawpos))].T).T[:,:3];rawids=np.array(ref['blendindices$0']).reshape(-1,int(ref['jointCount']));raww=np.array(ref['blendweights$0']).reshape(rawids.shape)
 for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
  if id(state) in seen:continue
  seen.add(id(state));pos=np.array(state['position$0']);assert len(pos)==len(rawpos);ids=np.array(state['blendindices$0']).reshape(-1,int(state['jointCount']));weights=np.array(state['blendweights$0']).reshape(ids.shape)
  for i in selected:
   pos[i]=target[i]+(long_fit_offset if mode=='long' or (mode=='proxy' and (i<10 or i>=26)) else 0);bag={}
   for j,w in zip(rawids[i],raww[i]):
    if w>1e-9:n=mapped(raw_names[int(j)],mode);bag[n]=bag.get(n,0.)+float(w)
   kept=sorted(bag.items(),key=lambda item:-item[1]);assert len(kept)<=4;ids[i]=0;weights[i]=0
   for k,(n,w) in enumerate(kept):ids[i,k]=index[n];weights[i,k]=w/sum(bag.values())
  state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in pos],dm.Vector3);state['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);state['blendweights$0']=dm.make_array(weights.flatten().tolist(),float)
  pi=np.array(state['position$0Indices']);assert np.array_equal(pi,np.array(ref['position$0Indices']));ni=np.array(state['normal$0Indices']);rni=np.array(ref['normal$0Indices']);normal=np.array(state['normal$0']);rnormal=np.array(ref['normal$0']);out=[dm.Vector3((rnormal[rni[k]] if int(i) in selected else normal[ni[k]]).tolist()) for k,i in enumerate(pi)];state['normal$0']=dm.make_array(out,dm.Vector3);state['normal$0Indices']=dm.make_array(list(range(len(out))),int)
rawnames={label:[j.name for j in next(e for e in doc.elements if e.type=='DmeModel')['jointList']] for label,doc in original.items()}
replace(meshes['PersonaCape60_Main'],og['dota_cape'],rawnames['dota_cape'],parts[1]['ids']+parts[2]['ids'],'long');replace(meshes['DetachedShort72'],og['dota_cape'],rawnames['dota_cape'],parts[0]['ids'],'short')
replace(meshes['PersonaCape60_CollarBowTie'],og['dota_shoulder'],rawnames['dota_shoulder'],shoulderparts[4]['ids'],'knot');replace(meshes['PersonaCape60_CollarBowTie'],og['dota_shoulder'],rawnames['dota_shoulder'],shoulderparts[8]['ids']+shoulderparts[9]['ids'],'bow')
roots=['iv_cloth_dota_cape_tail_a_0_l','iv_cloth_dota_cape_tail_a_0_r']
d.write(str(content/p['hero_dmx']),'binary',9)
# Move the original cages through exactly the same fit as their render surfaces.
for group in (0,4,5,8):
 rel=f'models/invoker_rem/personacape60/proxy_{group}.dmx';q=dm.load(str(source/rel));qm=next(e for e in q.elements if e.type=='DmeMesh')
 if group in (0,4):
  rawdoc=dm.load(str(ROOT/('reports/build60/recovered/invoker_kid_cloth_proxy'+(str(group) if group else '')+'.dmx')));rawmesh=next(e for e in rawdoc.elements if e.type=='DmeMesh');rn=[j.name for j in next(e for e in rawdoc.elements if e.type=='DmeModel')['jointList']]
  # The proxy skeleton has the same joint prefix; only its final mesh DAG differs.
  qnames=[j.name for j in next(e for e in q.elements if e.type=='DmeModel')['jointList']];saved_index=index;index={n:i for i,n in enumerate(qnames)};replace(qm,rawmesh,rn,range(len(rawmesh['currentState']['position$0'])),'proxy' if group==4 else 'bow');index=saved_index
 q.write(str(content/rel),'binary',9)
# Refit rear layer guards around the restored inner piece; outer fabric remains behind it.
j,parents=hierarchy(model);world=worlds(j,parents);short=np.array(meshes['DetachedShort72']['currentState']['position$0'])[parts[0]['ids']];path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text)
guards=[n for n in walk(doc) if n.get('_class')=='ClothShapeBox' and n.get('name','').startswith('inner64_barrier_')]
for side in ('l','r'):
 rows=sorted([n for n in guards if f'_{side}_' in n['name']],key=lambda n:n['name']);pts=short[short[:,1]>=bind_anchor[1]] if side=='l' else short[short[:,1]<bind_anchor[1]];zmin,zmax=pts[:,2].min(),pts[:,2].max()
 for segment,n in enumerate(rows):
  lo=zmax-(segment+1)*(zmax-zmin)/3;hi=zmax-segment*(zmax-zmin)/3;patch=pts[(pts[:,2]>=lo)&(pts[:,2]<=hi)];assert len(patch)>3;basis=np.array([[0.,0.,-1.],[1.,0.,0.],[0.,-1.,0.]]);center=patch.mean(0);center[0]=patch[:,0].min()-.015/.0254;fr=np.eye(4);fr[:3,:3]=basis;fr[:3,3]=center;local=np.linalg.inv(world['spine_3'])@fr;n['origin']=local[:3,3].tolist();n['angles']=euler(Rotation.from_matrix(local[:3,:3]).as_quat());extent=np.ptp((patch-patch.mean(0))@basis,axis=0)+np.array([.035,.025,0])/.0254;extent[2]=.04/.0254;n['dimensions']=extent.tolist()
constraints=next(n for n in walk(doc) if n.get('_class')=='AnimConstraintList')['children']
for name in roots:
 local=np.linalg.inv(world['spine_3'])@world[name]
 constraints.append({'_class':'AnimConstraintParent','name':'original75_torso_support_'+name,'children':[{'_class':'AnimConstraintSlave','parent_bone':name,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'spine_3','weight':1.,'relative_origin':local[:3,3].tolist(),'relative_angles':euler(Rotation.from_matrix(local[:3,:3]).as_quat())}]})
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n');shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v75_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build75';out.mkdir(exist_ok=True);(out/'authoring.json').write_text(json.dumps({'base_build':74,'source':'original Dota cape and shoulder DMX recovered in Build60','uniform_scale':scale,'long_attachment_fit_offset_source_units':long_fit_offset.tolist(),'source_to_bind':matrix.tolist(),'target_lower_crosshatch_idle_source_units':target_anchor.tolist(),'source_lower_crosshatch':source_anchor.tolist(),'long_root_follow_constraints':'spine_3','constraint_bones':roots,'preserves_existing_world_bind_frames':True,'recreated_components':{'dota_cape':[0,1,2],'dota_shoulder':[4,8,9]},'keeps_current_capelet_and_crosshatches':True,'native_game_tested':False},indent=2));print('AUTHORED75 original geometry scale',scale,'anchor',target_anchor)
