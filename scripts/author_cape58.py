"""Continuous existing-chain cape drape; no split-frame/per-point rig."""
import json,copy,shutil,re,numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds
old=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.58-continuous-cape',base='staging/v57_compiled',payload='staging/v58_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_cape58'),game=str(sdk/'game/citadel_addons/invoker_rem_cape58'),hero_dmx='models/invoker_rem/cape58/body.dmx');src=Path(old['content']);out=Path(p['content']);out.mkdir(parents=True,exist_ok=True);text=(src/old['hero_model']).read_text();doc=parse_kv3(text)
for n in walk(doc):
 for value in n.values():
  if isinstance(value,str) and len(value)<240 and (src/value).is_file():
   f=out/value;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/value,f)
d=dm.load(str(src/old['hero_dmx']));d.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');js,parents=hierarchy(model);w=worlds(js,parents);nw={k:v.copy() for k,v in w.items()};before={};after={}
for c in range(5):
 root=nw[f'iv_cloth_cape_{c}_0'][:3,3]*.0254
 for k in range(4):
  n=f'iv_cloth_cape_{c}_{k}';before[n]=(w[n][:3,3]*.0254).tolist();nw[n][:3,3]=np.array([root[0]-.09*k,root[1],root[2]-.14*k])/.0254;after[n]=(nw[n][:3,3]*.0254).tolist()
for n in before:
 local=np.linalg.inv(nw[parents[n]])@nw[n] if n in parents else nw[n];t=js[n]['transform'];t['position']=dm.Vector3(local[:3,3].tolist())
 for state in model['baseStates']:
  idx=[j.name for j in model['jointList']].index(n);state['transforms'][idx]['position']=dm.Vector3(local[:3,3].tolist())
from cloth_pose46 import Gltf
g=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');ref=next(q for q in g.primitives if q['material']=='invoker_kid_cape');labels=np.full(len(ref['positions']),-1)
for ci,c in enumerate(json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())):labels[c['ids']]=ci
mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Cape');v=mesh['currentState'];pts=np.array(v['position$0'])*.0254;gl=pts[:,[0,2,1]]*np.array([1,1,-1]);dist,ix=cKDTree(ref['positions']).query(gl);selected=np.flatnonzero(np.isin(labels[ix],[3,4])&(dist<2e-5));names=[j.name for j in model['jointList']];ids=np.array(v['blendindices$0']).reshape(-1,4);ws=np.array(v['blendweights$0']).reshape(-1,4);changed=[];original_points=pts.copy()
for i in selected:
 z=pts[i,2];release=float(np.clip((.84-z)/.10,0,1));release=release*release*(3-2*release)
 if release<=0:continue
 y=pts[i,1];cs=np.argsort([abs(after[f'iv_cloth_cape_{c}_0'][1]-y) for c in range(5)])[:2];ds=np.array([abs(after[f'iv_cloth_cape_{c}_0'][1]-y) for c in cs]);cw=(1/np.maximum(ds,.002));cw/=cw.sum();height=np.clip((.77-z)/.14,0,3);lo=int(np.floor(height));hi=min(lo+1,3);u=height-lo;row={}
 for c,a in zip(cs,cw):
  for k,b in [(lo,1-u),(hi,u)]:
   n=f'iv_cloth_cape_{c}_{k}';row[n]=row.get(n,0)+a*b
 if release<1:
  row={n:a*release for n,a in row.items()}
  for j,a in zip(ids[i],ws[i]):row[names[j]]=row.get(names[j],0)+a*(1-release)
 row=sorted(row.items(),key=lambda x:-x[1])[:4];total=sum(a for n,a in row);ids[i]=[names.index(n) for n,a in row]+[0]*(4-len(row));ws[i]=[a/total for n,a in row]+[0]*(4-len(row));target=sum(a*(after[f'iv_cloth_cape_{c}_{lo}'][0]*(1-u)+after[f'iv_cloth_cape_{c}_{hi}'][0]*u) for c,a in zip(cs,cw));same=selected[labels[ix[selected]]==labels[ix[i]]];kernel=np.exp(-.5*((original_points[same,2]-z)/.035)**2);center=float(np.average(original_points[same,0],weights=kernel));pts[i,0]=original_points[i,0]+release*(target-center);changed.append(int(i))
v['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in pts/.0254],dm.Vector3);v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(ws.flatten().tolist(),float)
# Recompute changed panel normals using existing corner-normal connectivity.
pi=np.array(v['position$0Indices']);ni=np.array(v['normal$0Indices']);norm=np.array(v['normal$0']);acc=np.zeros_like(norm);faces=np.array(mesh['faceSets'][0]['faces']).reshape(-1,4)[:,:3]
for face in faces:
 a,b,c=pts[pi[face]];n=np.cross(b-a,c-a)
 for corner in face:acc[ni[corner]]+=n
permitted=np.unique(ni[np.isin(pi,changed)]);length=np.linalg.norm(acc[permitted],axis=1);good=length>1e-12;norm[permitted[good]]=acc[permitted[good]]/length[good,None];v['normal$0']=dm.make_array([dm.Vector3(q.tolist()) for q in norm],dm.Vector3)
(out/p['hero_dmx']).parent.mkdir(parents=True,exist_ok=True);d.write(str(out/p['hero_dmx']),'binary',9)
for n in walk(doc):
 if n.get('filename')==old['hero_dmx']:n['filename']=p['hero_dmx']
raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(out/p['hero_model']).write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v58_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/v58_source.json').write_text(json.dumps({'changed_cape_vertices':changed,'controls_before_m':before,'controls_after_m':after,'all_other_meshes_untouched':True,'new_bones':0},indent=2));print('AUTHORED58',len(changed))

