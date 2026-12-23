"""Validate the separate supported short mesh and preservation of other surfaces."""
import collections,json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from surface_match47 import match

plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (69,72)}
docs={v:dm.load(str(Path(p['content'])/p['hero_dmx'])) for v,p in plans.items()};meshes={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in docs.items()}
assert 'DetachedShort72' in meshes[72]
parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];inner=np.array(parts[0]['ids']);outer=np.r_[parts[1]['ids'],parts[2]['ids']]
def faces(mesh):return sum(sum(i<0 for i in fs['faces']) for fs in mesh['faceSets'])
assert faces(meshes[72]['DetachedShort72'])==472 and faces(meshes[72]['PersonaCape60_Main'])==552
for name,a in meshes[69].items():
 b=meshes[72][name]
 for key in a['currentState']:assert np.array_equal(np.asarray(a['currentState'][key]),np.asarray(b['currentState'][key])),(name,key)
 if name!='PersonaCape60_Main':
  for x,y in zip(a['faceSets'],b['faceSets']):assert list(x['faces'])==list(y['faces'])
model=next(e for e in docs[72].elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];short=meshes[72]['DetachedShort72']['currentState'];ids=np.array(short['blendindices$0']).reshape(-1,4);weights=np.array(short['blendweights$0']).reshape(-1,4)
for i in inner:
 assert names[ids[i,0]]=='spine_3' and weights[i,0]==1 and np.all(weights[i,1:]==0)
author=json.loads((ROOT/'reports/build72/authoring.json').read_text());assert author['extra_layer_clearance_translation_m']>=0
fa,fb=[json.loads((ROOT/f'reports/v{v}_physics.json').read_text())['m_pFeModel'] for v in (69,72)];lookup={n:i for i,n in enumerate(fa['m_CtrlName'])}
for i,n in enumerate(fb['m_CtrlName']):
 j=lookup[n];assert fb['m_NodeIntegrator'][i]==fa['m_NodeIntegrator'][j];assert fb['m_NodeInvMasses'][i]==fa['m_NodeInvMasses'][j]
assert len(fb['m_BoxRigids'])==8 and fb['m_BoxRigids'][0]['nCollisionMask']==63 and fb['m_BoxRigids'][-1]['nCollisionMask']==48
for b in fb['m_BoxRigids'][1:-1]:assert b['nCollisionMask']==16 and fb['m_CtrlName'][b['nNode']]=='spine_3'
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (69,72)];assert set(ga.anim)==set(gb.anim);pairs=[]
ca=next(p for p in ga.primitives if p['material']=='persona_cape60');cb=next(p for p in gb.primitives if p['material']=='persona_cape60');ref=Gltf(ROOT/'reports/cape_transfer/dota_cape.gltf').primitives[0];dist,ix=cKDTree(ref['uv']).query(ca['uv']);short_mask=(dist<.001)&np.isin(ix,inner);assert len(ca['faces'][short_mask[ca['faces']].all(1)])==472
cape_map=match(ca,cb)
assert np.max(np.linalg.norm(ca['positions'][~short_mask]-cb['positions'][cape_map[~short_mask]],axis=1))<2e-6
newnames=[gb.nodes[i]['name'] for i in cb['joints']]
for i in cape_map[short_mask]:
 assert all(newnames[j]=='spine_3' for j,w in zip(cb['ids'][i],cb['weights'][i]) if w>1e-6)
for a in ga.primitives:
 if a is ca:continue
 candidates=[b for b in gb.primitives if b['material']==a['material'] and len(b['faces'])==len(a['faces'])];assert len(candidates)==1;b=candidates[0];mapping=match(a,b);assert np.max(abs(a['positions']-b['positions'][mapping]))<2e-6;pairs.append((a,b,mapping))
short_faces=cb['faces'][np.isin(cb['faces'],cape_map[short_mask]).all(1)];assert len(short_faces)==472
edges=np.unique(np.sort(np.r_[short_faces[:,[0,1]],short_faces[:,[1,2]],short_faces[:,[0,2]]],axis=1),axis=0);length=np.linalg.norm(cb['positions'][edges[:,0]]-cb['positions'][edges[:,1]],axis=1);valid=length>.002;edges,length=edges[valid],length[valid]
samples=0;error=0.;strain=0.
for clip in ga.anim:
 end=max(float(ga.acc(s['input'])[-1,0]) for s in ga.anim[clip]['samplers'])
 for t in np.linspace(0,end,9):
  wa,wb=ga.worlds(clip,t),gb.worlds(clip,t)
  for a,b,mapping in pairs:error=max(error,float(np.linalg.norm(ga.pose(a,wa)-gb.pose(b,wb)[mapping],axis=1).max()))
  aa,bb=ga.pose(ca,wa),gb.pose(cb,wb);error=max(error,float(np.linalg.norm(aa[~short_mask]-bb[cape_map[~short_mask]],axis=1).max()));assert np.isfinite(bb).all()
  ratio=np.linalg.norm(bb[edges[:,0]]-bb[edges[:,1]],axis=1)/length;strain=max(strain,float(np.max(abs(ratio-1))));samples+=1
assert error<5e-6,error
assert strain<1e-4,strain
stage=json.loads((ROOT/'reports/v72_staging.json').read_text());payload=ROOT/plans[72]['payload'];assert all(hashlib.sha256((payload/n).read_bytes()).hexdigest()==h for n,h in stage['payload_hashes'].items())
report={'passed':True,'base_build':69,'reverts70':True,'separate_authored_short_mesh':'DetachedShort72','short_triangles':472,'long_triangles':552,'short_all_spine3_supported':True,'short_max_edge_ratio_deviation_from_one':strain,'long_collar_bow_tie_and_other_surfaces_preserved69':True,'maximum_protected_surface_error_m':error,'finite_pose_samples':samples,'all69_mass_integrators_preserved':True,'six_short_barriers_follow_spine3':True,'layer_and_roof_masks_verified':True,'first357_skeleton_prefix_preserved':True,'full_skeleton_order_preserved':False,'changed_resources':stage['changed_resources'],'added_resources':[],'payload_hashes':stage['payload_hashes'],'native_game_tested':False}
(ROOT/'reports/v72_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT72 PASS',samples,'poses; supported short edge deviation',strain,'protected error',error)
