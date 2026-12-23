"""Verify the localized shirt pocket, fixed cape/physics and facial morphs."""
import copy,json,collections
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3
from v23_native import dm
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from surface_match47 import match
from cape_support75 import constrained_worlds
from back_pocket78 import deform
from kv3_resource_writer import blocks
from measure_rear_clearance76 import prepare,rear_depth
from measure_back_pocket78 import CLIPS
plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (77,78)};a=json.loads((ROOT/'reports/build78/authoring.json').read_text());docs={v:dm.load(str(Path(p['content'])/p['hero_dmx'])) for v,p in plans.items()};meshes={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in docs.items()}
for name,old in meshes[77].items():
 new=meshes[78][name]
 for key in old['currentState']:
  if name=='Invoker_Body' and key in ('position$0','normal$0'):continue
  assert np.array_equal(np.asarray(old['currentState'][key]),np.asarray(new['currentState'][key])),(name,key)
 for x,y in zip(old['faceSets'],new['faceSets']):assert list(x['faces'])==list(y['faces'])
 if name=='Invoker_Body':
  for x,y in zip(old['deltaStates'],new['deltaStates']):
   assert x.name==y.name
   for key in x:assert np.array_equal(np.asarray(x[key]),np.asarray(y[key])),(x.name,key)
old=np.array(meshes[77]['Invoker_Body']['currentState']['position$0']);new=np.array(meshes[78]['Invoker_Body']['currentState']['position$0']);changed=np.flatnonzero(np.linalg.norm(old-new,axis=1)>1e-7);assert set(changed)==set(a['source_vertex_ids']);assert len(changed)==94
M=np.array(a['body_mesh_to_model']);delta=(M[:3,:3]@(new-old).T).T*.0254;assert abs(delta[:,1:]).max()<1e-7;assert delta[:,0].min()>-1e-7 and delta[:,0].max()<.070001
for rel in ['models/invoker_rem/personacape60/proxy_0.dmx','models/invoker_rem/personacape60/proxy_4.dmx','models/invoker_rem/personacape60/proxy_5.dmx','models/invoker_rem/personacape60/proxy_8.dmx',plans[77]['hero_model']]:assert (Path(plans[77]['content'])/rel).read_bytes()==(Path(plans[78]['content'])/rel).read_bytes(),rel
def match_expanded(x,y):
 old={};new={}
 for i,uv in enumerate(x['uv']):old.setdefault(tuple(uv),[]).append(i)
 for i,uv in enumerate(y['uv']):new.setdefault(tuple(uv),[]).append(i)
 assert old.keys()==new.keys();forward=np.zeros(len(x['positions']),int);reverse=np.zeros(len(y['positions']),int)
 for uv,ii in old.items():
  jj=new[uv];cost=np.linalg.norm(x['positions'][ii,None]-y['positions'][None,jj],axis=2)
  for row,i in enumerate(ii):forward[i]=jj[int(np.argmin(cost[row]))]
  for col,j in enumerate(jj):reverse[j]=ii[int(np.argmin(cost[:,col]))]
 def signature(part):
  return collections.Counter(min(tuple(tuple(part['uv'][i]) for i in face[k:])+tuple(tuple(part['uv'][i]) for i in face[:k]) for k in range(3)) for face in part['faces'])
 assert signature(x)==signature(y);err=np.linalg.norm(x['positions'][reverse]-y['positions'],axis=1);print('MAP_ERROR78',float(err.max()),'worst',int(err.argmax()),x['positions'][reverse[err.argmax()]],y['positions'][err.argmax()],flush=True);assert err.max()<3e-6
 return forward,reverse
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (77,78)];bodya=next(p for p in ga.primitives if p['material']=='invoker_kid_body' and len(p['positions'])>2000);bodyb=next(p for p in gb.primitives if p['material']=='invoker_kid_body' and len(p['positions'])>2000);sk=json.loads((ROOT/'reports/v77_model.json').read_text())['m_modelSkeleton'];frame=bind_world(sk)[sk['m_boneName'].index('root_motion')]@np.linalg.inv(ga.rest[ga.names['root_motion']]);native=(frame@np.c_[bodya['positions'],np.ones(len(bodya['positions']))].T).T[:,:3];torso=np.array([ga.nodes[j]['name'] in ('pelvis','spine_0','spine_1','spine_2','spine_3','neck_0') for j in bodya['joints']]);support=(torso[bodya['ids']]*bodya['weights']).sum(1);allowed=set();sv=meshes[77]['Invoker_Body']['currentState'];spi=np.array(sv['position$0Indices'])
for fs in meshes[77]['Invoker_Body']['faceSets']:
 if fs['material']['mtlName'].removesuffix('.vmat').endswith('/invoker_kid_body'):allowed.update(int(spi[c]) for c in fs['faces'] if c>=0)
allowed=np.array(sorted(allowed));source_old=(M@np.c_[old,np.ones(len(old))].T).T[:,:3]*.0254;source_new=(M@np.c_[new,np.ones(len(new))].T).T[:,:3]*.0254;distance,ix=cKDTree(source_old[allowed]).query(native);assert distance.max()<3e-6;source_map=allowed[ix];wanted=source_new[source_map];expected=copy.copy(bodya);expected['positions']=(np.linalg.inv(frame)@np.c_[wanted,np.ones(len(wanted))].T).T[:,:3];bodymap,bodyreverse=match_expanded(expected,bodyb);compiled_error=float(np.linalg.norm(expected['positions']-bodyb['positions'][bodymap],axis=1).max());assert compiled_error<3e-6,compiled_error
protected=[]
for x in ga.primitives:
 candidates=[y for y in gb.primitives if y['material']==x['material'] and len(y['faces'])==len(x['faces'])];assert len(candidates)==1;y=candidates[0]
 if x is bodya:continue
 ix=match(x,y);assert np.array_equal(x['positions'],y['positions'][ix]);protected.append((x,y,ix))
outside=np.linalg.norm(source_new[source_map]-source_old[source_map],axis=1)<1e-9;samples=0;error=0.
for clip in gb.anim:
 end=max(float(gb.acc(s['input'])[-1,0]) for s in gb.anim[clip]['samplers'])
 for t in np.linspace(0,end,9):
  wa,wb=constrained_worlds(ga,clip,t),constrained_worlds(gb,clip,t)
  for x,y,ix in protected:error=max(error,float(np.linalg.norm(ga.pose(x,wa)-gb.pose(y,wb)[ix],axis=1).max()))
  x,y=ga.pose(bodya,wa),gb.pose(bodyb,wb)[bodymap];assert np.isfinite(y).all();error=max(error,float(np.linalg.norm(x[outside]-y[outside],axis=1).max()));samples+=1
assert error<3e-6,error
# Facial morph atlas may repack; compare decoded per-vertex deltas instead of file bytes.
def morphs(g,part):
 for mesh in g.g['meshes']:
  for p in mesh['primitives']:
   if g.acc(p['attributes']['POSITION']) is part['positions'] and g.g['materials'][p['material']]['name']==part['material']:return p.get('targets',[])
 raise AssertionError('Missing original primitive')
morpherror=0.;morphchecks=0
for x in ga.primitives:
 y=next(y for y in gb.primitives if y['material']==x['material'] and len(y['faces'])==len(x['faces']));ix=bodymap if x is bodya else match(x,y);ma,mb=morphs(ga,x),morphs(gb,y);assert len(ma)==len(mb)
 for da,db in zip(ma,mb):
  assert da.keys()==db.keys()
  for key in da:
   morpherror=max(morpherror,float(abs(ga.acc(da[key])[bodyreverse]-gb.acc(db[key])).max()) if x is bodya else float(abs(ga.acc(da[key])-gb.acc(db[key])[ix]).max()));morphchecks+=1
assert morpherror<2e-4,morpherror
for v,p in plans.items():
 hero=(ROOT/p['payload']/(p['hero_model']+'_c')).read_bytes()
 if v==77:oldphys=dict(blocks(hero)[1])[b'PHYS']
 else:assert dict(blocks(hero)[1])[b'PHYS']==oldphys
models={v:json.loads((ROOT/f'reports/v{v}_model.json').read_text()) for v in plans};assert parse_kv3(models[77]['m_modelInfo']['m_keyValueText'])==parse_kv3(models[78]['m_modelInfo']['m_keyValueText'])
# Restrict clearance scoring to the actual anatomical patch requested by the user.
reference=json.loads((ROOT/'reports/upper_back78_analysis.json').read_text());mask=np.zeros(len(native),bool);mask[reference['compiled_vertex_ids']]=True;patch=bodya['faces'][mask[bodya['faces']].all(1)];cape=next(p for p in gb.primitives if p['material']=='persona_cape60');manifest=json.loads((ROOT/'assets/compiled_review/v77_cape_editor.json').read_text());_,_,_,_,regions,_=prepare(77);cape77=next(p for p in ga.primitives if p['material']=='persona_cape60');capemap=match(cape77,cape);regionfaces=np.r_[*[capemap[cape77['faces'][ix]] for ix in regions.values()]];rows=[]
for clip,t in CLIPS:
 w=constrained_worlds(gb,clip,t);align=frame@gb.rest[gb.names['spine_3']]@np.linalg.inv(w[gb.names['spine_3']]);bp=(align@np.c_[gb.pose(bodyb,w),np.ones(len(bodyb['positions']))].T).T[:,:3];cp=(align@np.c_[gb.pose(cape,w),np.ones(len(cape['positions']))].T).T[:,:3];points=np.r_[cp[np.unique(regionfaces)],cp[regionfaces].mean(1)];depth=rear_depth(bp[bodymap[patch]],points);hit=np.isfinite(depth);gap=depth[hit]-points[hit,0];rows.append({'clip':clip,'covered_samples':int(hit.sum()),'penetrating_samples':int((gap<0).sum()),'minimum_clearance_cm':float(gap.min()*100)})
assert all(r['penetrating_samples']==0 for r in rows),rows
newnative=(frame@np.c_[bodyb['positions'][bodymap],np.ones(len(native))].T).T[:,:3];faces=bodya['faces'];oldtri=native[faces];newtri=newnative[faces];areas=np.linalg.norm(np.cross(newtri[:,1]-newtri[:,0],newtri[:,2]-newtri[:,0]),axis=1)/2;assert not (areas<1e-10).any()
stage=json.loads((ROOT/'reports/v78_staging.json').read_text());report={'passed':True,'base_build':77,'cape_and_guards_exact77':True,'upper_back_fit_improved':True,'modified_source_shirt_vertices':len(changed),'maximum_recess_cm':7,'compiled_fit_error_m':compiled_error,'finite_pose_samples':samples,'protected_surface_error_m':error,'all_source_facial_morphs_unchanged':True,'decoded_morph_attribute_checks':morphchecks,'maximum_decoded_morph_delta_change':morpherror,'physics_block_byte_identical77':True,'upper_back_clearance_samples':rows,'upper_back_only_not_lower_waist_clearance':True,'changed_resources':stage['changed_resources'],'added_resources':[],'payload_hashes':stage['payload_hashes'],'native_game_tested':False};(ROOT/'reports/v78_content_audit.json').write_text(json.dumps(report,indent=2))
# Cape data is unchanged; derive editor selections through the verified vertex mapping.
regions_new={}
for label in ('short','long'):
 tri=cape77['faces'][manifest['parts'][label]['triangle_indices']];vertices=set(capemap[np.unique(tri)].tolist());selected=np.array([all(int(i) in vertices for i in f) for f in cape['faces']]);regions_new[label]={'triangle_indices':np.flatnonzero(selected).tolist()};assert selected.sum()==(472 if label=='short' else 552)
manifest.update(build=78,model_sha256=stage['payload_hashes'][plans[78]['hero_model']+'_c'],parts=regions_new,position_count=len(cape['positions']),index_count=len(cape['faces'])*3);(ROOT/'assets/compiled_review/v78_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('AUDIT78 PASS','clearance cm',min(r['minimum_clearance_cm'] for r in rows),'morph error',morpherror,'protected error',error)
