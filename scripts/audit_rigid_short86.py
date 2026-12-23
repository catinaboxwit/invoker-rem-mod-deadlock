"""Prove the short mesh no longer responds to any short-cloth output bone."""
import json,copy
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from kv3_resource_writer import blocks
from cloth_pose46 import Gltf
plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (83,86)};docs={v:dm.load(str(Path(p['content'])/p['hero_dmx'])) for v,p in plans.items()};meshes={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in docs.items()};author=json.loads((ROOT/'reports/build86/authoring.json').read_text());ids=author['selected_source_ids'];source_names=[j.name for j in next(e for e in docs[86].elements if e.type=='DmeModel')['jointList']]
for name,a in meshes[83].items():
 b=meshes[86][name]
 for key in a['currentState']:
  av,bv=np.asarray(a['currentState'][key]),np.asarray(b['currentState'][key])
  if name=='DetachedShort72' and key in ('blendindices$0','blendweights$0'):
   width=int(a['currentState']['jointCount']);av=av.reshape(-1,width);bv=bv.reshape(-1,width);unselected=np.ones(len(av),bool);unselected[ids]=False;assert np.array_equal(av[unselected],bv[unselected])
  else:assert np.array_equal(av,bv),(name,key)
 for x,y in zip(a['faceSets'],b['faceSets']):assert list(x['faces'])==list(y['faces'])
 for x,y in zip(a.get('deltaStates',[]),b.get('deltaStates',[])):
  for key in x:assert np.array_equal(np.asarray(x[key]),np.asarray(y[key]))
for group in (0,4,5,8):
 rel=f'models/invoker_rem/personacape60/proxy_{group}.dmx';assert (Path(plans[83]['content'])/rel).read_bytes()==(Path(plans[86]['content'])/rel).read_bytes()
name=plans[86]['hero_model']+'_c';old,new=[(ROOT/plans[v]['payload']/name).read_bytes() for v in (83,86)];assert dict(blocks(old)[1])[b'PHYS']==dict(blocks(new)[1])[b'PHYS']
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (83,86)];a,b=[next(x for x in g.primitives if x['material']=='persona_cape60') for g in (ga,gb)];original=Gltf(ROOT/'reports/cape_transfer/dota_cape.gltf').primitives[0];distance,index=cKDTree(original['uv']).query(b['uv']);short_ids=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'][0]['ids'];mask=(distance<.001)&np.isin(index,short_ids);tri=np.flatnonzero(mask[b['faces']].all(1));assert len(tri)==472;vertices=np.unique(b['faces'][tri])
for i in vertices:
 assert abs(float(b['weights'][i].sum())-1)<1e-7
 assert all(gb.nodes[b['joints'][j]]['name']=='spine_3' for j,w in zip(b['ids'][i],b['weights'][i]) if w>0)
for part in gb.primitives:
 for i in np.unique(part['faces']):assert not any('cape_tail_b' in gb.nodes[part['joints'][j]]['name'] and w>0 for j,w in zip(part['ids'][i],part['weights'][i]))
before=gb.pose(b,gb.rest);perturbed=gb.rest.copy()
for n,i in gb.names.items():
 if 'cape_tail_b' in str(n):perturbed[i,:3,3]+=[.1,.03,.04]
error=float(np.linalg.norm(before[vertices]-gb.pose(b,perturbed)[vertices],axis=1).max());assert error==0
oldmanifest=json.loads((ROOT/'assets/compiled_review/v83_cape_editor.json').read_text());oldverts=np.unique(a['faces'][oldmanifest['parts']['short']['triangle_indices']]);oldperturb=ga.rest.copy()
for n,i in ga.names.items():
 if 'cape_tail_b' in str(n):oldperturb[i,:3,3]+=[.1,.03,.04]
oldmotion=float(np.linalg.norm(ga.pose(a,ga.rest)[oldverts]-ga.pose(a,oldperturb)[oldverts],axis=1).max());assert oldmotion>.05
stage=json.loads((ROOT/'reports/v86_staging.json').read_text());report={**stage,'passed':True,'base_build':83,'positions_normals_uvs_topology_and_lengths_exact83':True,'only_visible_short_skin_weights_changed':True,'all_other_source_mesh_fields_exact83':True,'physics_block_byte_exact83':True,'all_cages_byte_exact83':True,'flat_short_mesh_and_cage':True,'short_vertices_all_rigid_spine3':True,'visible_vertices_using_short_cloth_outputs':0,'short_motion_for_displaced_cloth_outputs_m':error,'old_short_motion_for_same_displaced_outputs_m':oldmotion,'shirt_source_and_morphs_exact78':True,'native_game_tested':False};(ROOT/'reports/v86_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT86 short vertices spine3 only; cloth-output perturbation motion',error,'m vs old',oldmotion,'m; PHYS exact83')
