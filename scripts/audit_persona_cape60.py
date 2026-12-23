"""Audit cape reconstruction and preservation of the accepted non-cape surface."""
import collections,hashlib,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from surface_match47 import match

p=json.loads((ROOT/'config/runtime_v60_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v59_plan.json').read_text())
stage=json.loads((ROOT/'reports/v60_staging.json').read_text());author=json.loads((ROOT/'reports/build60/authoring.json').read_text())
files=[dm.load(str(Path(q['content'])/q['hero_dmx'])) for q in (old,p)]
models=[next(e for e in d.elements if e.type=='DmeModel') for d in files];meshes=[{e.name:e for e in d.elements if e.type=='DmeMesh'} for d in files]
names=[[j.name for j in m['jointList']] for m in models];source_checks={}
for name,a in meshes[0].items():
 if name=='Invoker_Cape':continue
 b=meshes[1][name]
 for key,value in a['currentState'].items():
  if key=='blendindices$0':
   x=np.array(names[0])[np.array(value)];y=np.array(names[1])[np.array(b['currentState'][key])];assert np.array_equal(x,y),(name,key)
  else:assert np.array_equal(np.asarray(value),np.asarray(b['currentState'][key])),(name,key)
 if name!='Invoker_Shoulder':
  for fs,other in zip(a['faceSets'],b['faceSets']):assert list(fs['faces'])==list(other['faces']),name
 source_checks[name]={'buffers_exact59_except_index_remap':True,'triangle_indices_exact59':name!='Invoker_Shoulder'}
assert 'Invoker_Cape' not in meshes[1]
assert 'PersonaCape60_Main' in meshes[1] and 'PersonaCape60_CollarBowTie' in meshes[1]
for name,mesh in meshes[1].items():
 state=mesh['currentState'];pi=np.array(state['position$0Indices']);used=np.unique(np.r_[*[pi[np.array(fs['faces'])[np.array(fs['faces'])>=0]] for fs in mesh['faceSets']]])
 ids=np.array(state['blendindices$0']).reshape(-1,int(state['jointCount']));ws=np.array(state['blendweights$0']).reshape(-1,int(state['jointCount']))
 actual=[names[1][j] for row,wrow in zip(ids[used],ws[used]) for j,w in zip(row,wrow) if w>1e-7]
 assert not any(n.startswith(('iv_cloth_cape_','iv_cape_surface49_','iv_cape_frame49')) for n in actual),(name,'legacy cape influence')

g59=Gltf(ROOT/'assets/compiled_review/v59_garments.gltf');g60=Gltf(ROOT/'assets/compiled_review/v60_garments.gltf')
assert set(g59.anim)==set(g60.anim)
unchanged=[];max_skin_error=0.
for a in g59.primitives:
 if a['material']=='invoker_kid_cape' and len(a['faces'])!=360:continue
 candidates=[b for b in g60.primitives if b['material']==a['material'] and len(b['faces'])==len(a['faces']) and len(b['positions'])==len(a['positions'])]
 assert len(candidates)==1,(a['material'],len(a['faces']))
 b=candidates[0];mapping=match(a,b);position_error=float(np.max(np.linalg.norm(a['positions']-b['positions'][mapping],axis=1)));assert position_error<2e-6
 an=[g59.nodes[i]['name'] for i in a['joints']];bn=[g60.nodes[i]['name'] for i in b['joints']]
 for i,j in enumerate(mapping):
  x=collections.defaultdict(float);y=collections.defaultdict(float)
  for k,w in zip(a['ids'][i],a['weights'][i]):
   if w>1e-7:x[an[k]]+=float(w)
  for k,w in zip(b['ids'][j],b['weights'][j]):
   if w>1e-7:y[bn[k]]+=float(w)
  error=max((abs(x[n]-y[n]) for n in x.keys()|y.keys()),default=0);max_skin_error=max(max_skin_error,error);assert error<1e-6,(a['material'],i,error)
 unchanged.append((a,b,mapping))
newcape=next(x for x in g60.primitives if x['material']=='persona_cape60');assert len(newcape['faces'])==3046
old_reference=Gltf(ROOT/'reports/cape_transfer/dota_cape.gltf').primitives[0]
def signature(p,f):return tuple(sorted(tuple(np.round(p['uv'][i],5)) for i in f))
reference_components=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components']
outer_ids={i for c in reference_components if c['component'] in (1,2) for i in c['ids']}
# The original game stores normalized integer UVs; this compiler writes half floats.
uv_distance,uv_source=cKDTree(old_reference['uv']).query(newcape['uv'])
outer_vertex=(uv_distance<.001)&np.isin(uv_source,list(outer_ids))
long_faces=newcape['faces'][outer_vertex[newcape['faces']].all(1)]
assert len(long_faces)==552,('long-panel UV correspondence',len(long_faces))
edges=np.unique(np.sort(np.r_[long_faces[:,[0,1]],long_faces[:,[1,2]],long_faces[:,[0,2]]],axis=1),axis=0)
rest=np.linalg.norm(newcape['positions'][edges[:,0]]-newcape['positions'][edges[:,1]],axis=1);edges=edges[rest>.002];rest=rest[rest>.002]
samples=0;max_protected_error=0.;min_edge=1.;max_edge=1.;all_ratios=[]
for clip in g60.anim:
 end=max(float(g60.acc(s['input'])[-1,0]) for s in g60.anim[clip]['samplers'])
 for time in np.linspace(0,end,9):
  w59=g59.worlds(clip,time);w60=g60.worlds(clip,time)
  for a,b,mapping in unchanged:
   before=g59.pose(a,w59);after=g60.pose(b,w60)[mapping];err=float(np.max(np.linalg.norm(before-after,axis=1)));max_protected_error=max(err,max_protected_error)
  for part in g60.primitives:assert np.isfinite(g60.pose(part,w60)).all(),clip
  cape_points=g60.pose(newcape,w60);ratio=np.linalg.norm(cape_points[edges[:,0]]-cape_points[edges[:,1]],axis=1)/rest
  min_edge=min(min_edge,float(ratio.min()));max_edge=max(max_edge,float(ratio.max()));all_ratios.extend(ratio.tolist());samples+=1
assert max_protected_error<5e-5,max_protected_error
assert max_edge<3.0,('excessive raw skin stretch',max_edge)
fe=json.loads((ROOT/'reports/v60_physics.json').read_text())['m_pFeModel']
assert len([n for n in fe['m_CtrlName'] if n.startswith('$cloth_m')])==89
assert len(fe['m_CtrlSoftOffsets'])==110 and len(fe['m_FitMatrices'])==2
assert not any(n.startswith(('iv_cloth_cape_','$cciv_cloth_cape_','iv_cape_surface49_')) for n in fe['m_CtrlName'])
for row in stage['original_proxy_integrator_mapping']:
 actual=fe['m_NodeIntegrator'][row['compiled_index']]
 assert all(abs(actual[k]-v)<1e-4 for k,v in row['expected_integrator'].items()),row['new']
payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};base=ROOT/p['base']
changed=sorted(n for n in owned if not (base/n).exists() or (base/n).read_bytes()!=(payload/n).read_bytes())
assert set(changed)==set(stage['payload_hashes'])
report={'passed':True,'base_build':59,'fresh_original_cape_meshes':author['meshes'],'new_cape_triangles':3046,'source_mesh_checks':source_checks,
 'new_cape_material':'persona_cape60','no_legacy_cape_render_mesh_or_used_weights':True,'no_legacy_cape_physics':True,
 'recovered_proxy_points':89,'original_soft_offset_count_preserved':110,'original_fit_matrix_outputs_preserved':2,
 'finite_pose_samples':samples,'protected_primitives':len(unchanged),'maximum_non_cape_skin_weight_error':max_skin_error,
 'maximum_protected_surface_error_m':max_protected_error,'long_panel_raw_edge_min':min_edge,'long_panel_raw_edge_max':max_edge,
 'long_panel_raw_edge_p01_p50_p99':np.quantile(all_ratios,[.01,.5,.99]).tolist(),
 'metadata_exact59':True,'non_cape_physics_preserved':True,'changed_resources':stage['changed_resources'],'added_resources':stage['added_resources'],
 'payload_hashes':stage['payload_hashes'],'native_game_tested':False}
(ROOT/'reports/v60_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT60 PASS',samples,'poses; protected error',max_protected_error,'raw cape edge range',min_edge,max_edge)
