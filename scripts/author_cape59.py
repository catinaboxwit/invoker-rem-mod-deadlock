"""Repair cape in the correct mesh/native frames; keep panel identity and width."""
import copy,json,re,shutil,numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
old=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13';p=copy.deepcopy(old);p.update(version='0.1.0-runtime-test.59-cape-frame-repair',base='staging/v58_compiled',payload='staging/v59_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_cape59'),game=str(sdk/'game/citadel_addons/invoker_rem_cape59'),hero_dmx='models/invoker_rem/cape59/body.dmx');src=Path(old['content']);out=Path(p['content']);out.mkdir(parents=True,exist_ok=True);text=(src/old['hero_model']).read_text();doc=parse_kv3(text)
for n in walk(doc):
 for value in n.values():
  if isinstance(value,str) and len(value)<240 and (src/value).is_file():
   dest=out/value;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/value,dest)
d=dm.load(str(src/old['hero_dmx']));d.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');js,parents=hierarchy(model);names=[j.name for j in model['jointList']];w=worlds(js,parents);nw={k:v.copy() for k,v in w.items()};before={};after={}
# Only the two outer chains drive the long panels. Keep inner cape chains57.
for c,sign in ((0,-1),(4,1)):
 for k,(back,side,z) in enumerate(((-.225,.244,.77),(-.280,.20,.63),(-.350,.23,.49),(-.490,.38,.35))):
  name=f'iv_cloth_cape_{c}_{k}';before[name]=(w[name][:3,3]*.0254).tolist();nw[name][:3,3]=np.array([back,side*sign,z])/.0254;after[name]=(nw[name][:3,3]*.0254).tolist()
for n in before:
 local=np.linalg.inv(nw[parents[n]])@nw[n];pos=dm.Vector3(local[:3,3].tolist());js[n]['transform']['position']=pos
 for state in model['baseStates']:state['transforms'][names.index(n)]['position']=dm.Vector3(list(pos))
g=Gltf(ROOT/'assets/compiled_review/v57_garments.gltf');sk=json.loads((ROOT/'reports/v57_model.json').read_text())['m_modelSkeleton'];bind=bind_world(sk);i=sk['m_boneName'].index('root_motion');A=bind[i]@np.linalg.inv(g.rest[g.names['root_motion']]);C=np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1.]]);mesh_to_native=A@C;assert np.allclose(mesh_to_native[:3,:3],[[0,-1,0],[1,0,0],[0,0,1]],atol=1e-6)
ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');rp=next(q for q in ref.primitives if q['material']=='invoker_kid_cape');labels=np.full(len(rp['positions']),-1)
for ci,c in enumerate(json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())):labels[c['ids']]=ci
mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Cape');v=mesh['currentState'];pts=np.array(v['position$0'])*.0254;original=pts.copy();gl=(C@np.c_[pts,np.ones(len(pts))].T).T[:,:3];dist,ix=cKDTree(rp['positions']).query(gl);selected=np.flatnonzero(np.isin(labels[ix],[3,4])&(dist<2e-5));ids=np.array(v['blendindices$0']).reshape(-1,4);weights=np.array(v['blendweights$0']).reshape(-1,4);changed=[];rows=[]
curve=PchipInterpolator([.25,.30,.35,.42,.49,.56,.63,.70,.77,.84,.86],[0,.015,.05,.13,.18,.18,.13,.08,.04,0,0],extrapolate=False)
for vi in selected:
 z=float(pts[vi,2]);release=float(np.clip((.845-z)/.145,0,1));release=release*release*(3-2*release)
 ci=int(labels[ix[vi]]);chain=4 if ci==3 else 0;u=float(np.clip((.77-z)/.14,0,3));lo=int(np.floor(u));hi=min(lo+1,3);t=u-lo;row={'spine_3':1-release,f'iv_cloth_cape_{chain}_{lo}':release*(1-t)};n=f'iv_cloth_cape_{chain}_{hi}';row[n]=row.get(n,0)+release*t
 row=sorted(((n,a) for n,a in row.items() if a>1e-7),key=lambda q:(-q[1],q[0]))[:4];total=sum(a for n,a in row);ids[vi]=[names.index(n) for n,a in row]+[0]*(4-len(row));weights[vi]=[a/total for n,a in row]+[0.]*(4-len(row))
 # Mesh +Y is backward; native -X is backward. Never modify mesh lateral X.
 shift=float(curve(np.clip(z,.25,.86)));pts[vi,1]+=shift;changed.append(int(vi));rows.append({'id':int(vi),'component':ci,'outer_chain':chain,'release':release,'backward_shift_m':shift})
v['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in pts/.0254],dm.Vector3);v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(weights.flatten().tolist(),float)
# Carry the original shaded folds through the smooth displacement Jacobian.
pi=np.array(v['position$0Indices']);ni=np.array(v['normal$0Indices']);norm=np.array(v['normal$0']);orig_norm=norm.copy();done=set()
for corner,vi in enumerate(pi):
 if int(vi) not in set(changed) or int(ni[corner]) in done:continue
 z=float(original[vi,2]);slope=float(curve.derivative()(np.clip(z,.25,.86)));n=orig_norm[ni[corner]].copy();n[2]-=slope*n[1];n/=np.linalg.norm(n);norm[ni[corner]]=n;done.add(int(ni[corner]))
v['normal$0']=dm.make_array([dm.Vector3(q.tolist()) for q in norm],dm.Vector3)
assert np.array_equal(pts[:,0],original[:,0]) and np.array_equal(pts[:,2],original[:,2])
(out/p['hero_dmx']).parent.mkdir(parents=True,exist_ok=True);d.write(str(out/p['hero_dmx']),'binary',9)
for n in walk(doc):
 if n.get('filename')==old['hero_dmx']:n['filename']=p['hero_dmx']
guard=next(n for n in walk(doc) if n.get('name')=='cape44_only56_invoker_collision_spine_0');guard['radius0']=guard['radius1']=.19/.0254
raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(out/p['hero_model']).write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v59_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/v59_source.json').write_text(json.dumps({'changed_cape_vertices':changed,'mesh_to_native':mesh_to_native.tolist(),'controls_before_m':before,'controls_after_m':after,'rows':rows,'lateral_coordinates_and_heights_exact57':True,'restored_inner_chains57':True,'cape_only_torso_radius_m':.19,'new_bones':0},indent=2));print('AUTHORED59',len(changed),'vertices, proper mesh frame, dedicated left/right chains')
