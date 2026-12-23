"""Verify saved idle translation, unchanged visible lengths and protected content."""
import copy,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from surface_match47 import match
from garment_frames47 import bind_world
author=json.loads((ROOT/'reports/build74/authoring.json').read_text());layout=author['layout'];manifest=json.loads((ROOT/'assets/compiled_review/v73_cape_editor.json').read_text())
plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (73,74)}
meshes={v:{e.name:e for e in dm.load(str(Path(p['content'])/p['hero_dmx'])).elements if e.type=='DmeMesh'} for v,p in plans.items()}
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (73,74)];ca,cb=[next(x for x in g.primitives if x['material']=='persona_cape60') for g in (ga,gb)]
s=json.loads((ROOT/'reports/v73_model.json').read_text())['m_modelSkeleton'];frame=bind_world(s)[s['m_boneName'].index('root_motion')]@np.linalg.inv(ga.rest[ga.names['root_motion']]);units=np.eye(4);units[:3,:3]*=.0254;to_source=np.linalg.inv(units)@frame;to_gltf=np.linalg.inv(to_source)
native=(to_source@np.c_[ca['positions'],np.ones(len(ca['positions']))].T).T[:,:3];expected=copy.copy(ca);expected['positions']=ca['positions'].copy();masks=[]
for row in author['parts']:
 label='short' if row['component']==0 else 'long';name='DetachedShort72' if label=='short' else 'PersonaCape60_Main';ids=np.array(row['ids']);before=np.array(meshes[73][name]['currentState']['position$0'])[ids];after=np.array(meshes[74][name]['currentState']['position$0'])[ids];offsets=np.array(row['source_offsets']);assert np.max(np.linalg.norm(after-before-offsets,axis=1))<5e-6
 distance,index=cKDTree(before).query(native);mask=distance<.0002;masks.append(mask);expected['positions'][mask]+=(to_gltf[:3,:3]@offsets[index[mask]].T).T
for name,a in meshes[73].items():
 b=meshes[74][name]
 for key in a['currentState']:
  if name in ('DetachedShort72','PersonaCape60_Main') and key=='position$0':continue
  assert np.array_equal(np.asarray(a['currentState'][key]),np.asarray(b['currentState'][key])),(name,key)
 for x,y in zip(a['faceSets'],b['faceSets']):assert list(x['faces'])==list(y['faces'])
mapping=match(expected,cb);compiled_error=float(np.max(np.linalg.norm(expected['positions']-cb['positions'][mapping],axis=1)));assert compiled_error<4e-6,compiled_error
wa,wb=ga.worlds('weapon_stand_idle',0),gb.worlds('weapon_stand_idle',0);aa,bb=ga.pose(ca,wa),gb.pose(cb,wb);idle=[]
for label in ('short','long'):
 faces=ca['faces'][manifest['parts'][label]['triangle_indices']];indices=np.unique(faces);v=layout['parts'][label];delta=np.array(manifest['world_axes_per_cm'])@np.array([v['x'],v['y'],v['z']]);error=float(np.linalg.norm(bb[mapping[indices]]-aa[indices]-delta,axis=1).max());assert error<5e-6,(label,error)
 edges=np.unique(np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[0,2]]],axis=1),axis=0);length_a=np.linalg.norm(aa[edges[:,0]]-aa[edges[:,1]],axis=1);length_b=np.linalg.norm(bb[mapping[edges[:,0]]]-bb[mapping[edges[:,1]]],axis=1);edge_error=float(abs(length_a-length_b).max());assert edge_error<5e-6
 idle.append({'part':label,'max_saved_layout_position_error_m':error,'max_idle_edge_length_change_m':edge_error})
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
assert error<5e-6,error
fa,fb=[json.loads((ROOT/f'reports/v{v}_physics.json').read_text())['m_pFeModel'] for v in (73,74)];lookup={n:i for i,n in enumerate(fa['m_CtrlName'])}
for i,n in enumerate(fb['m_CtrlName']):
 j=lookup[n];assert fb['m_NodeIntegrator'][i]==fa['m_NodeIntegrator'][j];assert fb['m_NodeInvMasses'][i]==fa['m_NodeInvMasses'][j]
stage=json.loads((ROOT/'reports/v74_staging.json').read_text());report={'passed':True,'base_build':73,'saved_layout':layout,'layout_file':author['layout_file'],'compiled_position_error_m':compiled_error,'idle_layout_checks':idle,'all73_integrators_and_masses_preserved':True,'finite_pose_samples':samples,'protected_surface_error_m':error,'changed_resources':stage['changed_resources'],'added_resources':[],'payload_hashes':stage['payload_hashes'],'native_game_tested':False};(ROOT/'reports/v74_content_audit.json').write_text(json.dumps(report,indent=2))
# New preview baseline has the saved placement baked in; future controls start at zero.
original=Gltf(ROOT/'reports/cape_transfer/dota_cape.gltf').primitives[0];parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];dist,ids=cKDTree(original['uv']).query(cb['uv']);regions={}
for label,components in [('short',[0]),('long',[1,2])]:
 wanted=[i for part in parts if part['component'] in components for i in part['ids']];mask=(dist<.001)&np.isin(ids,wanted);tri=np.flatnonzero(mask[cb['faces']].all(1));assert len(tri)==(472 if label=='short' else 552);regions[label]={'triangle_indices':tri.tolist()}
manifest.update(build=74,model_sha256=stage['payload_hashes'][plans[74]['hero_model']+'_c'],parts=regions,position_count=len(cb['positions']),index_count=len(cb['faces'])*3,applied_layout=author['layout_file']);(ROOT/'assets/compiled_review/v74_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('AUDIT74 PASS',idle,'protected',error)
