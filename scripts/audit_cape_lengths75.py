"""Check original similarity, torso support, compiled geometry and protected assets."""
import json,copy
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from runtime_common import ROOT,parse_kv3
from v23_native import dm
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from surface_match47 import match
from cape_length73 import graph_data,distances
from cape_support75 import constrained_worlds,ROOTS
from book_orientation_v44 import token
author=json.loads((ROOT/'reports/build75/authoring.json').read_text());matrix=np.array(author['source_to_bind']);scale=author['uniform_scale'];parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts'];plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (74,75)}
meshes={v:{e.name:e for e in dm.load(str(Path(p['content'])/p['hero_dmx'])).elements if e.type=='DmeMesh'} for v,p in plans.items()};og={label:next(e for e in dm.load(str(next((ROOT/'reports/build60/original'/label).glob('*.dmx')))).elements if e.type=='DmeMesh') for label in ('dota_cape','dota_shoulder')};selected={};lengths=[]
for label,components,meshname in [('dota_cape',[0],'DetachedShort72'),('dota_cape',[1,2],'PersonaCape60_Main'),('dota_shoulder',[4,8,9],'PersonaCape60_CollarBowTie')]:
 ids=np.array([i for part in parts[label]['components'] if part['component'] in components for i in part['ids']]);selected[meshname]=ids;original=np.array(og[label]['currentState']['position$0']);actual=np.array(meshes[75][meshname]['currentState']['position$0']);expected=(matrix@np.c_[original[ids],np.ones(len(ids))].T).T[:,:3];expected+=np.array(author['long_attachment_fit_offset_source_units']) if meshname=='PersonaCape60_Main' else 0;assert np.max(np.linalg.norm(expected-actual[ids],axis=1))<4e-6
 if label=='dota_cape':
  for part in parts[label]['components']:
   if part['component'] not in components:continue
   ii,edges,roots=graph_data(og[label],part['ids'],original);target=distances(original[ii],edges,roots).max()*.0254*scale;current=distances(actual[ii],edges,roots).max()*.0254;assert abs(target-current)<2e-6;lengths.append({'component':part['component'],'original_uniform_scaled_length_m':target,'actual_m':current})
for name,mesh in meshes[74].items():
 actual=meshes[75][name]
 for key in mesh['currentState']:
  if name in selected and key in ('position$0','normal$0','normal$0Indices','blendindices$0','blendweights$0'):continue
  assert np.array_equal(np.asarray(mesh['currentState'][key]),np.asarray(actual['currentState'][key])),(name,key)
 for a,b in zip(mesh['faceSets'],actual['faceSets']):assert list(a['faces'])==list(b['faces'])
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (74,75)];ca,cb=[next(p for p in g.primitives if p['material']=='persona_cape60') for g in (ga,gb)];sk=json.loads((ROOT/'reports/v74_model.json').read_text())['m_modelSkeleton'];frame=bind_world(sk)[sk['m_boneName'].index('root_motion')]@np.linalg.inv(ga.rest[ga.names['root_motion']]);units=np.eye(4);units[:3,:3]*=.0254;to_source=np.linalg.inv(units)@frame;to_gltf=np.linalg.inv(to_source);source=(to_source@np.c_[ca['positions'],np.ones(len(ca['positions']))].T).T[:,:3];expected=copy.copy(ca);expected['positions']=ca['positions'].copy();masks=[]
for name,ids in selected.items():
 old=np.array(meshes[74][name]['currentState']['position$0'])[ids];new=np.array(meshes[75][name]['currentState']['position$0'])[ids];distance,index=cKDTree(old).query(source);mask=distance<.0003;masks.append(mask);expected['positions'][mask]=(to_gltf@np.c_[new[index[mask]],np.ones(mask.sum())].T).T[:,:3]
mapping=match(expected,cb);compiled_error=float(np.linalg.norm(expected['positions']-cb['positions'][mapping],axis=1).max());assert compiled_error<5e-6,compiled_error
protected=[]
for a in ga.primitives:
 if a is ca:continue
 candidates=[b for b in gb.primitives if b['material']==a['material'] and len(b['faces'])==len(a['faces'])];assert len(candidates)==1;b=candidates[0];ix=match(a,b);assert np.array_equal(a['positions'],b['positions'][ix]);protected.append((a,b,ix))
other=~np.any(masks,axis=0);samples=0;error=0.;rigid_error=0.
for clip in gb.anim:
 end=max(float(gb.acc(x['input'])[-1,0]) for x in gb.anim[clip]['samplers'])
 for time in np.linspace(0,end,9):
  wa,wb=ga.worlds(clip,time),constrained_worlds(gb,clip,time)
  for a,b,ix in protected:error=max(error,float(np.linalg.norm(ga.pose(a,wa)-gb.pose(b,wb)[ix],axis=1).max()))
  aa,bb=ga.pose(ca,wa),gb.pose(cb,wb);assert np.isfinite(bb).all();error=max(error,float(np.linalg.norm(aa[other]-bb[mapping[other]],axis=1).max()))
  # Original strand shapes remain rigid under skeletal goals; FE adds cloth in-game.
  sp=gb.names['spine_3'];motion=wb[sp]@np.linalg.inv(gb.rest[sp]);ids=np.flatnonzero(np.any(masks[:2],axis=0));wanted=(motion@np.c_[cb['positions'][mapping[ids]],np.ones(len(ids))].T).T[:,:3];rigid_error=max(rigid_error,float(np.linalg.norm(wanted-bb[mapping[ids]],axis=1).max()));samples+=1
assert error<6e-6,error
assert rigid_error<6e-6,rigid_error
model75=json.loads((ROOT/'reports/v75_model.json').read_text());meta=parse_kv3(model75['m_modelInfo']['m_keyValueText']);meta74=parse_kv3(json.loads((ROOT/'reports/v74_model.json').read_text())['m_modelInfo']['m_keyValueText']);assert meta['BoneConstraintList'][:-2]==meta74['BoneConstraintList'];assert {k:v for k,v in meta.items() if k!='BoneConstraintList'}=={k:v for k,v in meta74.items() if k!='BoneConstraintList'}
for rule,name in zip(meta['BoneConstraintList'][-2:],ROOTS):
 assert rule['_class']=='CParentConstraint' and rule['m_slaves'][0]['m_nBoneHash']==token(name) and rule['m_targets'][0]['m_nBoneHash']==token('spine_3');target=rule['m_targets'][0];native=bind_world(model75['m_modelSkeleton']);names=model75['m_modelSkeleton']['m_boneName'];relative=np.linalg.inv(native[names.index('spine_3')])@native[names.index(name)];assert np.linalg.norm(np.array(target['m_vOffset'])*.0254-relative[:3,3])<3e-6;assert (Rotation.from_quat(target['m_qOffset'])*Rotation.from_matrix(relative[:3,:3]).inv()).magnitude()<3e-5
fa,fb=[json.loads((ROOT/f'reports/v{v}_physics.json').read_text())['m_pFeModel'] for v in (74,75)];lookup={n:i for i,n in enumerate(fa['m_CtrlName'])}
for i,n in enumerate(fb['m_CtrlName']):
 j=lookup[n];assert fb['m_NodeIntegrator'][i]==fa['m_NodeIntegrator'][j];assert fb['m_NodeInvMasses'][i]==fa['m_NodeInvMasses'][j]
stage=json.loads((ROOT/'reports/v75_staging.json').read_text());report={'passed':True,'base_build':74,'original_similarity_verified':True,'uniform_scale':scale,'lengths':lengths,'compiled_position_error_m':compiled_error,'finite_pose_samples':samples,'protected_surface_error_m':error,'torso_supported_goal_shape_error_m':rigid_error,'all74_integrators_and_masses_preserved':True,'existing_metadata_preserved_plus_two_parent_constraints':True,'changed_resources':stage['changed_resources'],'added_resources':[],'payload_hashes':stage['payload_hashes'],'native_game_tested':False};(ROOT/'reports/v75_content_audit.json').write_text(json.dumps(report,indent=2))
original_cape=Gltf(ROOT/'reports/cape_transfer/dota_cape.gltf').primitives[0];distance,index=cKDTree(original_cape['uv']).query(cb['uv']);regions={}
for label,components in [('short',[0]),('long',[1,2])]:
 ids=[i for p in parts['dota_cape']['components'] if p['component'] in components for i in p['ids']];mask=(distance<.001)&np.isin(index,ids);tri=np.flatnonzero(mask[cb['faces']].all(1));assert len(tri)==(472 if label=='short' else 552);regions[label]={'triangle_indices':tri.tolist()}
manifest=json.loads((ROOT/'assets/compiled_review/v74_cape_editor.json').read_text());manifest.update(build=75,model_sha256=stage['payload_hashes'][plans[75]['hero_model']+'_c'],parts=regions,position_count=len(cb['positions']),index_count=len(cb['faces'])*3,torso_follow=[{'bone':n,'target':'spine_3','relative_matrix':(np.linalg.inv(gb.rest[gb.names['spine_3']])@gb.rest[gb.names[n]]).T.flatten().tolist()} for n in ROOTS],original_geometry_scale=scale);manifest.pop('applied_layout',None);(ROOT/'assets/compiled_review/v75_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('AUDIT75 PASS',lengths,'protected',error,'torso',rigid_error)
