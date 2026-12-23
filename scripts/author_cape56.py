"""Selective Build44 cape rollback on the current Build55 character."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm
from cloth_pose46 import Gltf
from cape_goal51 import apply_goals
old=json.loads((ROOT/'config/runtime_v55_plan.json').read_text());refplan=json.loads((ROOT/'config/runtime_v44_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13';p=copy.deepcopy(old);p.update(version='0.1.0-runtime-test.56-build44-cape',base='staging/v55_compiled',payload='staging/v56_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_cape44_56'),game=str(sdk/'game/citadel_addons/invoker_rem_cape44_56'),hero_dmx='models/invoker_rem/cape44_56/body_cape44.dmx',compile_sources=[old['hero_model']]);src=Path(old['content']);out=Path(p['content']);out.mkdir(parents=True,exist_ok=True);text=(src/old['hero_model']).read_text();doc=parse_kv3(text);rtext=(Path(refplan['content'])/refplan['hero_model']).read_text();rdoc=parse_kv3(rtext)
for n in walk(doc):
 for value in n.values():
  if isinstance(value,str) and len(value)<240 and (src/value).is_file():
   f=out/value;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/value,f)
d=dm.load(str(src/old['hero_dmx']));r=dm.load(str(Path(refplan['content'])/refplan['hero_dmx']));d.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');rm=next(e for e in r.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];rn=[j.name for j in rm['jointList']];lookup={n:i for i,n in enumerate(names)};meshes={e.name:e for e in d.elements if e.type=='DmeMesh'};refs={e.name:e for e in r.elements if e.type=='DmeMesh'};gref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');rp=next(p for p in gref.primitives if p['material']=='invoker_kid_cape');labels=np.full(len(rp['positions']),-1)
for ci,c in enumerate(json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())):labels[c['ids']]=ci
rawtog=lambda pts:np.asarray(pts)[:,[0,2,1]]*np.array([1,1,-1])*.0254
selection={};oldcapeweights={}
for name in ('Invoker_Cape','Invoker_Shoulder'):
 rv=refs[name]['currentState'];v=meshes[name]['currentState'];assert len(rv['position$0'])==len(v['position$0']);dist,ix=cKDTree(rp['positions']).query(rawtog(rv['position$0']));mask=np.isin(labels[ix],[0,1,2,3,4])&(dist<2e-5);indices=np.flatnonzero(mask);selection[name]=indices.tolist();pos=np.array(v['position$0']);pos[indices]=np.array(rv['position$0'])[indices];ids=np.array(v['blendindices$0']).reshape(-1,4);ws=np.array(v['blendweights$0']).reshape(-1,4);ri=np.array(rv['blendindices$0']).reshape(-1,4);rw=np.array(rv['blendweights$0']).reshape(-1,4)
 if name=='Invoker_Cape':oldcapeweights={i:{rn[int(j)]:float(w) for j,w in zip(ri[i],rw[i]) if w>0} for i in range(len(pos))}
 for i in indices:ids[i]=[lookup[rn[int(j)]] for j in ri[i]];ws[i]=rw[i]
 v['position$0']=dm.make_array([dm.Vector3(x.tolist()) for x in pos],dm.Vector3);v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(ws.flatten().tolist(),float);pi=np.array(v['position$0Indices']);rpi=np.array(rv['position$0Indices']);ni=np.array(v['normal$0Indices']);rni=np.array(rv['normal$0Indices']);assert np.array_equal(pi,rpi) and np.array_equal(ni,rni);norm=np.array(v['normal$0']);norm[ni[mask[pi]]]=np.array(rv['normal$0'])[rni[mask[rpi]]];v['normal$0']=dm.make_array([dm.Vector3(x.tolist()) for x in norm],dm.Vector3)
# The current ribbon's two lower supports refer to the later cape rig. Remap
# only those influences to44 cape weights, back-binding to retain its posed fit.
g=Gltf(ROOT/'assets/compiled_review/v55_garments.gltf');gp=next(p for p in g.primitives if p['material']=='invoker_kid_cape');sk=json.loads((ROOT/'reports/v55_model.json').read_text())['m_modelSkeleton'];world=g.worlds('weapon_stand_idle',0);previous=apply_goals(g,sk,world,json.loads((ROOT/'config/v49_cape_frame.json').read_text())['frames']);table={g.nodes[j]['name']:i for i,j in enumerate(gp['joints'])}
def matrix(row,pose):return sum(w*(pose[gp['joints'][table[n]]]@gp['bind'][table[n]]) for n,w in row.items())
original=dm.load(str(src/old['hero_dmx']));oldmesh=next(e for e in original.elements if e.type=='DmeMesh' and e.name=='Invoker_Cape');ov=oldmesh['currentState'];oi=np.array(ov['blendindices$0']).reshape(-1,4);ow=np.array(ov['blendweights$0']).reshape(-1,4);mapping={}
for name in names:
 if not name.startswith('iv_cape_surface49_'):continue
 vids=np.flatnonzero((oi[:,0]==lookup[name])&(ow[:,0]>.999));row={}
 for i in vids:
  for bone,w in oldcapeweights[int(i)].items():row[bone]=row.get(bone,0.)+w/len(vids)
 if row:mapping[name]=row
sv=meshes['Invoker_Shoulder']['currentState'];sp=rawtog(sv['position$0']);si=np.array(sv['blendindices$0']).reshape(-1,4);sw=np.array(sv['blendweights$0']).reshape(-1,4);ribbon_changes=[];maxerror=0.
for i in range(len(sp)):
 row={names[int(j)]:float(w) for j,w in zip(si[i],sw[i]) if w>0}
 if not any(n.startswith('iv_cape_surface49_') for n in row):continue
 target=(matrix(row,previous)@np.r_[sp[i],1])[:3];new={}
 for n,w in row.items():
  for bone,part in mapping.get(n,{n:1.}).items():new[bone]=new.get(bone,0.)+w*part
 kept=sorted(new.items(),key=lambda q:-q[1])[:4];total=sum(w for n,w in kept);new={n:w/total for n,w in kept};sp[i]=(np.linalg.inv(matrix(new,world))@np.r_[target,1])[:3];si[i]=[lookup[n] for n in new]+[0]*(4-len(new));sw[i]=list(new.values())+[0.]*(4-len(new));maxerror=max(maxerror,float(np.linalg.norm((matrix(new,world)@np.r_[sp[i],1])[:3]-target)));ribbon_changes.append(i)
sv['position$0']=dm.make_array([dm.Vector3(x.tolist()) for x in sp[:,[0,2,1]]*np.array([1,-1,1])/.0254],dm.Vector3);sv['blendindices$0']=dm.make_array(si.flatten().tolist(),int);sv['blendweights$0']=dm.make_array(sw.flatten().tolist(),float)
root=doc['rootNode']['children'];soft=next(n for n in root if n['_class']=='Softbody');rsoft=next(n for n in rdoc['rootNode']['children'] if n['_class']=='Softbody');capechains={n['name']:n for n in walk(rsoft) if n.get('_class')=='ClothChain' and n.get('name','').startswith(('cape_','dota_collar_'))};shapes={n['name']:n for n in walk(rsoft) if n.get('_class') in ('ClothShapeBox','ClothShapeCapsule')};removed=[]
def clean(node):
 if 'children' not in node:return
 result=[]
 for n in node['children']:
  name=n.get('name','');kind=n.get('_class','')
  if name.startswith(('cape_surface49_','iv_cape_surface49_','cape48_','layer51_','ribbon53_')) or name=='outer_cape_torso_clearance47':removed.append(name);continue
  if kind=='ClothChain' and name in capechains:
   n=copy.deepcopy(capechains[name])
   for row in n['chain']['joints']:
    for layer in range(4):row['collision_layer_'+str(layer)]=layer==3
   for layer in range(4):n['chain']['attrs']['collision_layer_'+str(layer)]={'default':layer==3,'display':'cape44 layer','show':True}
  clean(n);result.append(n)
 node['children']=result
clean(soft);cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children']
for name,n in shapes.items():
 n=copy.deepcopy(n);n['name']='cape44_only56_'+name
 for layer in range(4):n['cloth_collision_layer'+str(layer)]=layer==3
 cloth.append(n)
constraints=next(n for n in root if n['_class']=='AnimConstraintList')['children'];constraints[:]=[n for n in constraints if not n.get('name','').startswith(('cape_neutral_frame49','layer51_shoulder_'))]
(out/p['hero_dmx']).parent.mkdir(parents=True,exist_ok=True);d.write(str(out/p['hero_dmx']),'binary',9);next(n for n in next(n for n in root if n['_class']=='RenderMeshList')['children'] if n.get('filename')==old['hero_dmx'])['filename']=p['hero_dmx'];raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(out/p['hero_model']).write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v56_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v56_cape44.json').write_text(json.dumps({'restored_source_positions':selection,'restored_chains':list(capechains),'removed_later_cape_nodes':removed,'cape_only_collision_mask':8,'build44_collider_copies':list(shapes),'ribbon_compatibility_vertices':ribbon_changes,'ribbon_idle_preservation_max_error_m':maxerror,'surface_influence_substitutions':mapping},indent=2));print('AUTHORED56', {n:len(v) for n,v in selection.items()},len(capechains),'original cape chains;',len(ribbon_changes),'ribbon compatibility vertices')
