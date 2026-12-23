"""Rebuild the cape from freshly extracted Persona meshes and cloth proxy source."""
import copy,hashlib,json,re,shutil
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds,transform

OUT=ROOT/'reports/build60';OUT.mkdir(exist_ok=True)
SDK=ROOT.parent/'tools/Reduced_CSDK_13'
old=json.loads((ROOT/'config/runtime_v59_plan.json').read_text())
plan=copy.deepcopy(old)
plan.update(version='0.1.0-runtime-test.60-original-persona-cape',base='staging/v59_compiled',
 payload='staging/v60_compiled',content=str(SDK/'content/citadel_addons/invoker_rem_personacape60'),
 game=str(SDK/'game/citadel_addons/invoker_rem_personacape60'),hero_dmx='models/invoker_rem/personacape60/body.dmx',
 compile_sources=[old['hero_model']],cape_material='models/invoker_rem/personacape60/persona_cape60.vmat')
source=Path(old['content']);content=Path(plan['content']);content.mkdir(parents=True,exist_ok=True)
text=(source/old['hero_model']).read_text();doc=parse_kv3(text)
for node in walk(doc):
 for value in node.values():
  if isinstance(value,str) and len(value)<240 and (source/value).is_file():
   dest=content/value;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,dest)

d=dm.load(str(source/old['hero_dmx']));d.allow_random_ids=True
model=next(e for e in d.elements if e.type=='DmeModel');joints,parents=hierarchy(model);target=worlds(joints,parents)
original=dm.load(str(ROOT/'reports/build60/recovered/invoker_kid_cloth_proxy4.dmx'))
om=next(e for e in original.elements if e.type=='DmeModel');oj,op=hierarchy(om);ow=worlds(oj,op)
bone_map=json.loads((ROOT/'reports/cape_transfer/transfer_blueprint.json').read_text())['bone_mapping']
SCALE=.44
ends={'pelvis':'spine_0','spine_0':'spine_1','spine_1':'spine_2','spine_2':'spine_3','spine_3':'neck_0','neck_0':'head'}
for side in ('L','R'):ends.update({f'clavicle_{side}':f'arm_upper_{side}',f'arm_upper_{side}':f'arm_lower_{side}',f'arm_lower_{side}':f'hand_{side}'})
fit={}
for name in ow:
 if name not in target:continue
 a,b=ow[name][:3,3],target[name][:3,3]
 endpoint=ends.get(name)
 if endpoint and endpoint in ow and endpoint in target:
  sv=ow[endpoint][:3,3]-a;tv=target[endpoint][:3,3]-b
  axis=sv/np.linalg.norm(sv);ratio=np.linalg.norm(tv)/np.linalg.norm(sv)
  rot=R.align_vectors([tv/np.linalg.norm(tv)],[axis])[0].as_matrix()
  linear=rot@(SCALE*np.eye(3)+(ratio-SCALE)*np.outer(axis,axis))
 else:linear=SCALE*(target[name][:3,:3]@ow[name][:3,:3].T)
 m=np.eye(4);m[:3,:3]=linear;m[:3,3]=b-linear@a;fit[name]=m

def anchor(name):
 if name.startswith('deltoid_0_'):return 'arm_upper_'+name[-1]
 n=name
 while n not in fit:
  n=op.get(n)
  if n is None:raise ValueError(('No anatomical fitting anchor',name))
 return n

def mapped(name):
 if name in bone_map:return bone_map[name]['target_name']
 if name in joints:return name
 if name.startswith('deltoid_0_'):return 'arm_upper_'+name[-1]
 if name.startswith('thigh_0_'):return 'leg_upper_'+name[-1]
 raise ValueError(('Unexpected garment skin bone',name))

def clone(element,cache=None):
 cache={} if cache is None else cache
 if element is None:return None
 if element in cache:return cache[element]
 result=d.add_element(element.name,element.type);cache[element]=result
 for k,v in element.items():
  if isinstance(v,dm.Element):result[k]=clone(v,cache)
  elif isinstance(v,dm._ElementArray):result[k]=dm.make_array([clone(e,cache) for e in v],dm.Element)
  elif isinstance(v,dm._Array):result[k]=dm.make_array(list(v),v.type)
  else:result[k]=v
 return result

def set_transform(t,m):
 u,_,vt=np.linalg.svd(m[:3,:3]);rot=u@vt
 if np.linalg.det(rot)<0:u[:,-1]*=-1;rot=u@vt
 t['position']=dm.Vector3(m[:3,3].tolist());t['orientation']=dm.Quaternion(R.from_matrix(rot).as_quat().tolist())

recovered=parse_kv3((OUT/'recovered/persona.vmdl').read_text())
clearance_path=ROOT/'config/v60_clearance_fit.json'
clearance=json.loads(clearance_path.read_text()) if clearance_path.exists() else None
capsules=[]
for source_cap in [n for n in walk(recovered) if n.get('_class')=='ClothShapeCapsule']:
 n=copy.deepcopy(source_cap);parent=n['parent_bone'];n['name']='persona60_'+n['name'];f=fit[parent]
 for key in ('point0','point1'):n[key]=(np.linalg.inv(target[parent])@f@ow[parent]@np.r_[n[key],1])[:3].tolist()
 n['radius0']*=SCALE;n['radius1']*=SCALE
 if clearance:
  n['radius0']=n['radius1']=clearance['capsule_radii_source_units'][parent]
  shift=np.array(clearance['capsule_parent_local_shifts_source_units'][parent])
  for key in ('point0','point1'):n[key]=(np.array(n[key])+shift).tolist()
 for layer in range(4):n['cloth_collision_layer'+str(layer)]=layer==3
 capsules.append(n)

new_world={}
for n,row in bone_map.items():
 dest=row['target_name'];m=fit[anchor(n)]@ow[n];u,_,vt=np.linalg.svd(m[:3,:3]);m[:3,:3]=u@vt;new_world[dest]=m

# Fit the physical cage first, then transport its actual bone frames and render skin.
# This preserves front/back fabric offsets instead of projecting both render layers onto one surface.
source_fe=json.loads((ROOT/'reports/cape_transfer/dota_persona_PHYS.json').read_text())['m_pFeModel']
source_ids={n:i for i,n in enumerate(source_fe['m_CtrlName'])};proxy_before={};proxy_after={};fitted_proxy_arrays={}
for group in (0,4,5,8):
 filename='invoker_kid_cloth_proxy'+(str(group) if group else '')+'.dmx'
 q=dm.load(str(OUT/'recovered'/filename));qm=next(e for e in q.elements if e.type=='DmeModel');qnames=[j.name for j in qm['jointList']]
 v=next(e for e in q.elements if e.type=='DmeMesh')['currentState'];count=int(v['jointCount']);ids=np.array(v['blendindices$0']).reshape(-1,count);weights=np.array(v['blendweights$0']).reshape(-1,count);positions=np.array(v['position$0']);fitted=[]
 for pt,row,ws in zip(positions,ids,weights):
  matrix=sum(float(w)*fit[anchor(qnames[int(j)])] for j,w in zip(row,ws) if w>1e-9);fitted.append((matrix@np.r_[pt,1])[:3])
 fitted=np.array(fitted);projected=fitted.copy();simulated=np.array(v['cloth_enable$0'])>.5
 if clearance:
  for iteration in range(12):
   for cap in capsules:
    endpoints=(target[cap['parent_bone']]@np.c_[np.array([cap['point0'],cap['point1']]),np.ones(2)].T).T[:,:3]
    a,b=endpoints;axis=b-a;u=np.clip((projected-a)@axis/(axis@axis),0,1);nearest=a+u[:,None]*axis;delta=projected-nearest;length=np.linalg.norm(delta,axis=1)
    radius=cap['radius0']+clearance['rest_clearance_m']/.0254;inside=(length<radius)&simulated
    if not inside.any():continue
    # Fixed attachments may intentionally sit inside a body guard. Free rear cloth must exit to the rear,
    # while the front tie exits forwards; a shortest radial exit can push a near-axis point to the wrong side.
    direction=np.array([1. if group==8 else -1.,0.,0.]);points=projected[inside].copy();lo=np.zeros(len(points));hi=np.full(len(points),radius*3)
    for _ in range(28):
     mid=(lo+hi)*.5;trial=points+mid[:,None]*direction;t=np.clip((trial-a)@axis/(axis@axis),0,1);distance=np.linalg.norm(trial-a-t[:,None]*axis,axis=1)
     outside=distance>=radius;hi=np.where(outside,mid,hi);lo=np.where(outside,lo,mid)
    projected[inside]=points+hi[:,None]*direction
 for slot,(before,after) in enumerate(zip(fitted,projected)):
  sid=source_ids[f'$cloth_m{group}p{slot}'];proxy_before[sid]=before;proxy_after[sid]=after
 fitted_proxy_arrays[group]=projected

def basis(record,points):
 x=points[record['nNodeX1']]-points[record['nNodeX0']];x/=np.linalg.norm(x)
 y=points[record['nNodeY1']]-points[record['nNodeY0']];y-=x*np.dot(x,y);assert np.linalg.norm(y)>1e-6;y/=np.linalg.norm(y)
 return np.column_stack((x,y,np.cross(x,y)))

corrections={};old_world={n:m.copy() for n,m in new_world.items()}
reverses={r['nBoneCtrl']:r['nTargetNode'] for r in source_fe['m_ReverseOffsets']}
for record in source_fe['m_NodeBases']:
 name=source_fe['m_CtrlName'][record['nNode']]
 if name not in bone_map:continue
 dest=bone_map[name]['target_name'];rotation=basis(record,proxy_after)@basis(record,proxy_before).T;node=reverses[record['nNode']]
 m=old_world[dest].copy();m[:3,:3]=rotation@m[:3,:3];m[:3,3]=proxy_after[node]+rotation@(m[:3,3]-proxy_before[node]);new_world[dest]=m
begin=0
for record in source_fe['m_FitMatrices']:
 rows=source_fe['m_FitWeights'][begin:record['nEnd']];begin=record['nEnd'];name=source_fe['m_CtrlName'][record['nNode']]
 if name not in bone_map:continue
 a=np.array([proxy_before[r['nNode']] for r in rows]);b=np.array([proxy_after[r['nNode']] for r in rows]);weights=np.array([r['flWeight'] for r in rows]);weights/=weights.sum();ca=weights@a;cb=weights@b
 u,_,vt=np.linalg.svd((a-ca).T@((b-cb)*weights[:,None]));rotation=vt.T@u.T
 if np.linalg.det(rotation)<0:vt[-1]*=-1;rotation=vt.T@u.T
 delta=np.eye(4);delta[:3,:3]=rotation;delta[:3,3]=cb-rotation@ca;dest=bone_map[name]['target_name'];new_world[dest]=delta@old_world[dest]
for n in bone_map:
 dest=bone_map[n]['target_name'];corrections[n]=new_world[dest]@np.linalg.inv(old_world[dest])

new_bones=[]
for n,row in bone_map.items():
 dest=row['target_name']
 if dest not in joints:
  bone=d.add_element(dest,'DmeJoint');bone['transform']=d.add_element(dest,'DmeTransform');bone['children']=dm.make_array([],dm.Element)
  model['jointList'].append(bone);joints[dest]=bone;new_bones.append(dest)
 oldparent=parents.get(dest)
 if oldparent and oldparent!=row['target_parent']:
  joints[oldparent]['children']=dm.make_array([c for c in joints[oldparent]['children'] if c!=joints[dest]],dm.Element)
 parent=row['target_parent'];parents[dest]=parent
 if not any(c==joints[dest] for c in joints[parent]['children']):joints[parent]['children'].append(joints[dest])
 local=np.linalg.inv(new_world.get(parent,target.get(parent)))@new_world[dest]
 set_transform(joints[dest]['transform'],local)
 for state in model['baseStates']:
  existing=next((t for t in state['transforms'] if t.name==dest),None)
  if existing is None:existing=d.add_element(dest,'DmeTransform');state['transforms'].append(existing)
  set_transform(existing,local)

# Remove the previous cape's render object, preserving all retained skin identities by name.
old_names=[j.name for j in model['jointList']]
old_cape=next(e for e in d.elements if e.type=='DmeDag' and e.name=='Invoker_Cape')
def unlink(node,discard):
 if 'children' in node:
  node['children']=dm.make_array([c for c in node['children'] if c!=discard],dm.Element)
  for c in node['children']:unlink(c,discard)
unlink(model,old_cape)
model['jointList']=dm.make_array([j for j in model['jointList'] if j!=old_cape],dm.Element)
for state in model['baseStates']:state['transforms']=dm.make_array([t for t in state['transforms'] if t.name!='Invoker_Cape'],dm.Element)
new_names=[j.name for j in model['jointList']];index={n:i for i,n in enumerate(new_names)}
for mesh in [e for e in d.elements if e.type=='DmeMesh' and e.name!='Invoker_Cape']:
 state=mesh['currentState']
 if 'blendindices$0' in state:
  state['blendindices$0']=dm.make_array([index[old_names[int(i)]] for i in state['blendindices$0']],int)

parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']
shoulder_selection=set(i for comp in parts['dota_shoulder']['components'] if comp['component'] in (0,1,3,4,8,9,12,13) for i in comp['ids'])
old_shoulder=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Shoulder')
assert len(old_shoulder['currentState']['position$0'])==2056
removed_faces=0
for fs in old_shoulder['faceSets']:
 pi=np.array(old_shoulder['currentState']['position$0Indices']);polys=[];face=[]
 for corner in fs['faces']:
  if corner<0:
   if face:
    if all(int(pi[i]) in shoulder_selection for i in face):removed_faces+=1
    else:polys.extend(face+[-1])
   face=[]
  else:face.append(int(corner))
 fs['faces']=dm.make_array(polys,int)

fresh_records=[]
def transform_state(state,source_names,influence_slots=4):
 pos=np.array(state['position$0'],float);jc=int(state['jointCount']);ids=np.array(state['blendindices$0']).reshape(-1,jc);weights=np.array(state['blendweights$0']).reshape(-1,jc)
 matrices=np.empty((len(pos),4,4));new_ids=np.zeros((len(pos),influence_slots),int);new_weights=np.zeros((len(pos),influence_slots),float)
 for i,(row,ws) in enumerate(zip(ids,weights)):
  m=np.zeros((4,4));dest={}
  for j,w in zip(row,ws):
   if w<=1e-9:continue
   name=source_names[int(j)];m+=w*(corrections.get(name,np.eye(4))@fit[anchor(name)]);key=mapped(name);dest[key]=dest.get(key,0.)+float(w)
  matrices[i]=m
  kept=sorted(dest.items(),key=lambda x:-x[1])[:influence_slots];total=sum(w for n,w in kept)
  new_ids[i,:len(kept)]=[index[n] for n,w in kept];new_weights[i,:len(kept)]=[w/total for n,w in kept]
 fitted=np.einsum('nij,nj->ni',matrices,np.c_[pos,np.ones(len(pos))])[:,:3]
 state['position$0']=dm.make_array([dm.Vector3(p.tolist()) for p in fitted],dm.Vector3)
 state['jointCount']=influence_slots;state['blendindices$0']=dm.make_array(new_ids.flatten().tolist(),int);state['blendweights$0']=dm.make_array(new_weights.flatten().tolist(),float)
 if 'normal$0' in state:
  normals=np.array(state['normal$0']);pi=np.array(state['position$0Indices']);ni=np.array(state['normal$0Indices']);acc=np.zeros_like(normals)
  inverse=np.linalg.inv(matrices[:,:3,:3]).transpose(0,2,1)
  for a,b in zip(pi,ni):acc[b]+=inverse[a]@normals[b]
  length=np.linalg.norm(acc,axis=1);good=length>1e-12;acc[good]/=length[good,None];acc[~good]=normals[~good]
  state['normal$0']=dm.make_array([dm.Vector3(p.tolist()) for p in acc],dm.Vector3)
 if 'tangent$0' in state['vertexFormat']:
  state['vertexFormat']=dm.make_array([x for x in state['vertexFormat'] if x!='tangent$0'],str)
  del state['tangent$0']
  if 'tangent$0Indices' in state:del state['tangent$0Indices']
 return fitted

for label,newname,selection in [('dota_cape','PersonaCape60_Main',None),('dota_shoulder','PersonaCape60_CollarBowTie',shoulder_selection)]:
 sd=dm.load(str(next((OUT/'original'/label).glob('*.dmx'))));sm=next(e for e in sd.elements if e.type=='DmeModel')
 source_names=[j.name for j in sm['jointList']];original_mesh=next(e for e in sd.elements if e.type=='DmeMesh')
 mesh=clone(original_mesh);mesh.name=newname;state=mesh['currentState'];fitted=transform_state(state,source_names)
 if selection is not None:
  pi=np.array(state['position$0Indices'])
  for fs in mesh['faceSets']:
   keep=[];face=[]
   for corner in fs['faces']:
    if corner<0:
     if face and all(int(pi[i]) in selection for i in face):keep.extend(face+[-1])
     face=[]
    else:face.append(int(corner))
   fs['faces']=dm.make_array(keep,int)
 for fs in mesh['faceSets']:fs['material']['mtlName']=plan['cape_material']
 dag=d.add_element(newname,'DmeDag');dag['transform']=d.add_element(newname,'DmeTransform');set_transform(dag['transform'],np.eye(4));dag['shape']=mesh;dag['visible']=True;dag['children']=dm.make_array([],dm.Element)
 model['children'].append(dag);model['jointList'].append(dag);index[dag.name]=len(model['jointList'])-1
 for bs in model['baseStates']:
  t=d.add_element(newname,'DmeTransform');set_transform(t,np.eye(4));bs['transforms'].append(t)
 fresh_records.append({'mesh':newname,'source_vertices':len(fitted),'used_vertices':len(selection) if selection is not None else len(fitted),
  'triangles':sum(sum(i<0 for i in fs['faces']) for fs in mesh['faceSets'])})

dest=content/plan['hero_dmx'];dest.parent.mkdir(parents=True,exist_ok=True);d.write(str(dest),'binary',9)

# Use four recovered original proxy imports. Keep the target skeleton/binds identical in every input.
imports=[];proxy_report=[]
for group in (0,4,5,8):
 filename='invoker_kid_cloth_proxy'+(str(group) if group else '')+'.dmx'
 pd=dm.load(str(OUT/'recovered'/filename));pm=next(e for e in pd.elements if e.type=='DmeModel');ps_names=[j.name for j in pm['jointList']];ps=next(e for e in pd.elements if e.type=='DmeMesh')['currentState']
 # Materialize a new skeleton-only model from the just-written hero; source bind transforms are never indexed by offset.
 q=dm.load(str(dest));q.allow_random_ids=True;qm=next(e for e in q.elements if e.type=='DmeModel')
 qnames=[j.name for j in qm['jointList']];qi={n:i for i,n in enumerate(qnames)}
 for e in q.elements:
  if e.type=='DmeDag' and e.get('shape') is not None:e['shape']=None
 # Import the original proxy shape through the datamodel's cross-document element import.
 shape=next(e for e in pd.elements if e.type=='DmeMesh');dag=q.add_element('PersonaProxy60_'+str(group),'DmeDag');dag['transform']=q.add_element(dag.name,'DmeTransform');set_transform(dag['transform'],np.eye(4));dag['shape']=shape;dag['visible']=True;dag['children']=dm.make_array([],dm.Element)
 qm['children'].append(dag);qm['jointList'].append(dag)
 for state in qm['baseStates']:
  t=q.add_element(dag.name,'DmeTransform');set_transform(t,np.eye(4));state['transforms'].append(t)
 # transform_state uses the shared hero index map; the proxy's starting joint list is identical to that hero.
 assert all(qi[n]==i for n,i in index.items())
 fitted=transform_state(ps,ps_names,influence_slots=int(ps['jointCount']))
 fitted=fitted_proxy_arrays[group]
 ps['position$0']=dm.make_array([dm.Vector3(pt.tolist()) for pt in fitted],dm.Vector3)
 # Sheet gravity paint uses native acceleration units. Scale acceleration with character size to retain source timing.
 ps['cloth_gravity$0']=dm.make_array((np.array(ps['cloth_gravity$0'])*SCALE).tolist(),float)
 for layer in range(4):
  key=f'cloth_collision_layer_{layer}$0'
  if key not in ps['vertexFormat']:ps['vertexFormat'].append(key)
  ps[key]=dm.make_array([1. if layer==3 else 0.]*len(fitted),float);ps[key+'Indices']=dm.make_array(list(ps['position$0Indices']),int)
 path='models/invoker_rem/personacape60/proxy_'+str(group)+'.dmx';q.write(str(content/path),'binary',9)
 rule=copy.deepcopy(next(n for n in walk(recovered) if n.get('_class')=='ClothProxyMeshFile' and Path(n['filename']).name==filename))
 rule.update(name='persona60_proxy_'+str(group),filename=path,add_bones_to_render_mesh=False)
 imports.append(rule);proxy_report.append({'group':group,'positions':fitted.tolist(),'nodes':len(fitted),
  'pinned':int(np.sum(np.array(ps['cloth_enable$0'])==0)),'source_file':filename,'source_gravity_scaled_by':SCALE})

root=doc['rootNode']['children'];soft=next(n for n in root if n['_class']=='Softbody')
removed=[]
def old_cape_node(n):
 kind=n.get('_class');name=n.get('name','');bone=n.get('cloth_node_root_bone','')
 if kind=='ClothChain' and any(j.get('joint_name') in {r['target_name'] for r in bone_map.values()} for j in n.get('chain',{}).get('joints',[])):return True
 if kind=='ClothChain' and name.startswith('cape_'):return True
 if name.startswith(('cape44_only56_','cape_surface','cape48_','layer51_','ribbon53_','dota_collar','dota_bow','dota_tie')):return True
 if bone.startswith(('iv_cloth_cape_','iv_cape_surface49_','iv_cloth_dota_cape_collar_','iv_cloth_dota_bow_rear_','iv_cloth_dota_tie_')):return True
 return False
def clean(node):
 if 'children' not in node:return
 keep=[]
 for child in node['children']:
  if old_cape_node(child):removed.append(child.get('name',''));continue
  clean(child);keep.append(child)
 node['children']=keep
clean(soft)
root[:]=[n for n in root if n['_class']!='ClothProxyMeshList'];root.append({'_class':'ClothProxyMeshList','children':imports})
cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children']
for bone in ('spine_1','spine_2','spine_3','clavicle_L','clavicle_R'):
 if not any(n.get('cloth_node_root_bone')==bone for n in walk(soft)):
  cloth.append({'_class':'ClothNode','name':'persona60_anchor_'+bone,'cloth_node_root_bone':bone,'is_static_node':True,'origin':[0.,0.,0.],'angles':[0.,0.,0.]})
cloth.extend(copy.deepcopy(capsules))

for n in walk(doc):
 if n.get('filename')==old['hero_dmx']:n['filename']=plan['hero_dmx']
raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw)
(content/plan['hero_model']).write_text(raw)

# Fresh Dota material extraction, translated into the same supported Deadlock PBR interface.
material_source=OUT/'material_original';texture_dir=content/'materials/models/invoker_rem/personacape60';texture_dir.mkdir(parents=True,exist_ok=True)
def stage_texture(filename,name):
 dest=texture_dir/(name+'.png');shutil.copy2(material_source/filename,dest);return dest.relative_to(content).as_posix()
values={'shader':'pbr.vfx','F_USE_NPR_LIGHTING':'1','F_USE_STATUS_EFFECTS_PROXY':'1',
 'TextureColor1':stage_texture('invoker_kid_cape_color.png','color'),
 'TextureNormal1':stage_texture('invoker_kid_cape_normal.png','normal'),
 'TextureMetalness1':stage_texture('invoker_kid_cape_metalnessmask_4d331e10_metalnessmask.png','metalness'),
 'TextureRimLightMask1':stage_texture('invoker_kid_cape_40cae68c_rimmask.png','rim'),
 'TextureAmbientOcclusion1':'[1 1 1 0]','g_vColorTint1':'[1 1 1 0]'}
rough=Image.open(material_source/'invoker_kid_cape_40cae68c_specexp.png').convert('L').point([round(255*max(.35,min(.95,(2/(2+24*v/255))**.25))) for v in range(256)])
rough.save(texture_dir/'roughness.png');values['TextureRoughness1']=(texture_dir/'roughness.png').relative_to(content).as_posix()
material=content/plan['cape_material'];material.parent.mkdir(parents=True,exist_ok=True);material.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in values.items())+'}\n')
game=Path(plan['game']);shutil.copytree(ROOT/plan['base'],game,dirs_exist_ok=True)
(ROOT/'config/runtime_v60_plan.json').write_text(json.dumps(plan,indent=2))
report={'base_build':59,'new_bones':new_bones,'recreated_bone_mapping':bone_map,'meshes':fresh_records,'old_shoulder_faces_removed':removed_faces,
 'removed_cloth_nodes':removed,'proxy_imports':proxy_report,'capsules':capsules,'scale':SCALE,
 'source_cape_geometry_from_current_build_reused':False,'material_source':'fresh Dota compiled material extraction','material':plan['cape_material'],
 'fit_frames':{n:m.tolist() for n,m in fit.items()},'new_bone_world_frames':{n:m.tolist() for n,m in new_world.items()},
 'base_source_sha256':hashlib.sha256((source/old['hero_dmx']).read_bytes()).hexdigest(),
 'clearance_fit':clearance,'maximum_proxy_fit_displacement_m':max(np.linalg.norm(proxy_after[i]-v)*.0254 for i,v in proxy_before.items()),
 'clearance_fit_transports_proxy_bone_frames_and_render_skin':True,'native_physics_tested':False}
(OUT/'authoring.json').write_text(json.dumps(report,indent=2));print('Authored original Persona cape60:',fresh_records,'proxies',[(p['group'],p['nodes']) for p in proxy_report],'new bones',len(new_bones),'removed old faces',removed_faces)
