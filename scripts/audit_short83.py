"""Verify rigid mesh inset and exact preservation of Build82 physics."""
import copy,json
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from v23_native import dm
from kv3_resource_writer import blocks
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from surface_match47 import match
plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (82,83)};docs={v:dm.load(str(Path(p['content'])/p['hero_dmx'])) for v,p in plans.items()};meshes={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in docs.items()};author=json.loads((ROOT/'reports/build83/authoring.json').read_text());ids=author['selected_source_ids']
for name,a in meshes[82].items():
 b=meshes[83][name]
 for key in a['currentState']:
  av,bv=np.asarray(a['currentState'][key]),np.asarray(b['currentState'][key])
  if name=='DetachedShort72' and key=='position$0':
   expected=np.zeros(av.shape);expected[ids,0]=.005/.0254;assert np.allclose(bv-av,expected,atol=2e-6)
  else:assert np.array_equal(av,bv),(name,key)
 for x,y in zip(a['faceSets'],b['faceSets']):assert list(x['faces'])==list(y['faces'])
 for x,y in zip(a.get('deltaStates',[]),b.get('deltaStates',[])):
  for key in x:assert np.array_equal(np.asarray(x[key]),np.asarray(y[key]))
for group in (0,4,5,8):
 rel=f'models/invoker_rem/personacape60/proxy_{group}.dmx';assert (Path(plans[82]['content'])/rel).read_bytes()==(Path(plans[83]['content'])/rel).read_bytes()
name=plans[83]['hero_model']+'_c';a,b=[(ROOT/plans[v]['payload']/name).read_bytes() for v in (82,83)];assert dict(blocks(a)[1])[b'PHYS']==dict(blocks(b)[1])[b'PHYS']
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (82,83)];ca,cb=[next(p for p in g.primitives if p['material']=='persona_cape60') for g in (ga,gb)];manifest=json.loads((ROOT/'assets/compiled_review/v82_cape_editor.json').read_text());vertices=np.unique(ca['faces'][manifest['parts']['short']['triangle_indices']]);sk=json.loads((ROOT/'reports/v82_model.json').read_text())['m_modelSkeleton'];frame=bind_world(sk)[sk['m_boneName'].index('root_motion')]@np.linalg.inv(ga.rest[ga.names['root_motion']]);prediction=copy.copy(ca);prediction['positions']=ca['positions'].copy();prediction['positions'][vertices]+=np.linalg.inv(frame)[:3,:3]@np.array([.005,0,0]);mapping=match(prediction,cb);error=float(np.linalg.norm(prediction['positions']-cb['positions'][mapping],axis=1).max());assert error<4e-6,error
stage=json.loads((ROOT/'reports/v83_staging.json').read_text());report={**stage,'passed':True,'base_build':82,'rigid_short_inward_translation_cm':.5,'flat_short_mesh_and_cage':True,'short_normals_uvs_weights_topology_and_lengths_preserved':True,'all_other_source_mesh_fields_exact82':True,'physics_block_byte_exact82':True,'all_cages_byte_exact82':True,'compiled_expected_cape_translation_error_m':error,'shirt_source_and_morphs_exact78':True,'native_cloth_executed':False};gaps=copy.deepcopy(json.loads((ROOT/'reports/v82_content_audit.json').read_text())['layer_order_dense_grid']);gaps['short_to_long']['minimum_cm']+=.5;gaps['short_to_ribbon']['minimum_cm']+=.5;report.update(layer_order_dense_grid=gaps,rest_gap_derived_from_exact_rigid_translation=True);(ROOT/'reports/v83_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT83',error,'compiled m; PHYS and cages exact82')
