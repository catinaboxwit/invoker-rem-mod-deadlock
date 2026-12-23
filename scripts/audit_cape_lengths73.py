"""Validate restored path lengths, fixed centers, preserved physics and editor regions."""
import copy,hashlib,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from cape_length73 import graph_data,distances
from cloth_pose46 import Gltf
from surface_match47 import match
from garment_frames47 import bind_world

plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (63,72,73)};docs={v:dm.load(str(Path(p['content'])/p['hero_dmx'])) for v,p in plans.items()};meshes={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in docs.items()};parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];refmesh=meshes[63]['PersonaCape60_Main'];ref=np.array(refmesh['currentState']['position$0']);author=json.loads((ROOT/'reports/build73/authoring.json').read_text());lengths=[]
for part in parts:
 index=part['component'];name='DetachedShort72' if index==0 else 'PersonaCape60_Main';ids,edges,roots=graph_data(refmesh,part['ids'],ref);before=np.array(meshes[72][name]['currentState']['position$0'])[ids];after=np.array(meshes[73][name]['currentState']['position$0'])[ids];wanted=distances(ref[ids],edges,roots).max()*.0254;actual=distances(after,edges,roots).max()*.0254;shift=float(np.linalg.norm(before.mean(0)-after.mean(0))*.0254);assert abs(actual-wanted)<3e-6 and shift<2e-6;lengths.append({'component':index,'reference_m':wanted,'actual_m':actual,'center_shift_m':shift})
for name,a in meshes[72].items():
 b=meshes[73][name]
 for key in a['currentState']:
  if name in ('DetachedShort72','PersonaCape60_Main') and key in ('position$0','normal$0','normal$0Indices'):continue
  assert np.array_equal(np.asarray(a['currentState'][key]),np.asarray(b['currentState'][key])),(name,key)
 for x,y in zip(a['faceSets'],b['faceSets']):assert list(x['faces'])==list(y['faces'])
fa,fb=[json.loads((ROOT/f'reports/v{v}_physics.json').read_text())['m_pFeModel'] for v in (72,73)];lookup={n:i for i,n in enumerate(fa['m_CtrlName'])}
for i,n in enumerate(fb['m_CtrlName']):
 j=lookup[n];assert fb['m_NodeIntegrator'][i]==fa['m_NodeIntegrator'][j];assert fb['m_NodeInvMasses'][i]==fa['m_NodeInvMasses'][j]
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (72,73)];ca,cb=[next(x for x in g.primitives if x['material']=='persona_cape60') for g in (ga,gb)];original=Gltf(ROOT/'reports/cape_transfer/dota_cape.gltf').primitives[0];s=json.loads((ROOT/'reports/v72_model.json').read_text())['m_modelSkeleton'];root=s['m_boneName'].index('root_motion');frame=bind_world(s)[root]@np.linalg.inv(ga.rest[ga.names['root_motion']]);units=np.eye(4);units[:3,:3]*=.0254;to_source=np.linalg.inv(units)@frame;to_gltf=np.linalg.inv(to_source);expected=copy.copy(ca);expected['positions']=ca['positions'].copy();distance,source_id=cKDTree(original['uv']).query(ca['uv']);masks=[]
for part in parts:
 name='DetachedShort72' if part['component']==0 else 'PersonaCape60_Main';sourcepoints=np.array(meshes[72][name]['currentState']['position$0'])[part['ids']];nativepoints=(to_source@np.c_[ca['positions'],np.ones(len(ca['positions']))].T).T[:,:3];dd,_=cKDTree(sourcepoints).query(nativepoints);mask=(distance<.001)&np.isin(source_id,part['ids'] if part['component']==0 else [i for part2 in parts if part2['component'] in (1,2) for i in part2['ids']])&(dd<.0002);masks.append(mask);matrix=to_gltf@np.array(author['part_matrices'][str(part['component'])])@to_source;expected['positions'][mask]=(matrix@np.c_[ca['positions'][mask],np.ones(mask.sum())].T).T[:,:3]
mapping=match(expected,cb);print('compiled error',np.max(np.linalg.norm(expected['positions']-cb['positions'][mapping],axis=1)));assert np.max(np.linalg.norm(expected['positions']-cb['positions'][mapping],axis=1))<4e-6
protected=[]
for a in ga.primitives:
 if a is ca:continue
 candidates=[b for b in gb.primitives if b['material']==a['material'] and len(b['faces'])==len(a['faces'])];assert len(candidates)==1;b=candidates[0];ix=match(a,b);assert np.array_equal(a['positions'],b['positions'][ix]);protected.append((a,b,ix))
other=~np.any(masks,axis=0);samples=0;error=0.
for clip in gb.anim:
 end=max(float(gb.acc(x['input'])[-1,0]) for x in gb.anim[clip]['samplers'])
 for t in np.linspace(0,end,9):
  wa,wb=ga.worlds(clip,t),gb.worlds(clip,t)
  for a,b,ix in protected:error=max(error,float(np.linalg.norm(ga.pose(a,wa)-gb.pose(b,wb)[ix],axis=1).max()))
  aa,bb=ga.pose(ca,wa),gb.pose(cb,wb);assert np.isfinite(bb).all();error=max(error,float(np.linalg.norm(aa[other]-bb[mapping[other]],axis=1).max()));samples+=1
assert error<5e-6
stage=json.loads((ROOT/'reports/v73_staging.json').read_text());report={'passed':True,'base_build':72,'normal_length_reference':63,'lengths':lengths,'centers_preserved':True,'no_object_translation_or_rotation':True,'all72_integrators_and_masses_preserved':True,'finite_pose_samples':samples,'protected_surface_error_m':error,'changed_resources':stage['changed_resources'],'added_resources':[],'payload_hashes':stage['payload_hashes'],'native_game_tested':False};(ROOT/'reports/v73_content_audit.json').write_text(json.dumps(report,indent=2))
# Editor axes: X lateral, Y up, Z outward/back. Units are centimeters.
editor_axes=np.linalg.inv(frame)[:3,:3]@np.array([[0,0,-1],[1,0,0],[0,1,0]])*.01
newdistance,newsource=cKDTree(original['uv']).query(cb['uv']);regions={}
for label,component_ids in [('short',[0]),('long',[1,2])]:
 ids=[i for part in parts if part['component'] in component_ids for i in part['ids']];mask=(newdistance<.001)&np.isin(newsource,ids);tri=np.flatnonzero(mask[cb['faces']].all(1));assert len(tri)==(472 if label=='short' else 552);regions[label]={'triangle_indices':tri.tolist()}
manifest={'schema':'invoker-cape-editor/v1','build':73,'model_sha256':stage['payload_hashes'][plans[73]['hero_model']+'_c'],'material':'persona_cape60','position_count':len(cb['positions']),'index_count':len(cb['faces'])*3,'world_axes_per_cm':editor_axes.tolist(),'units':'cm','axes':'x-side_y-up_z-back','parts':regions,'lengths_restored':True};(ROOT/'assets/compiled_review/v73_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('AUDIT73 PASS',json.dumps(lengths),'protected error',error)
