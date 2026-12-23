import json,collections
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from surface_match47 import match
from v23_native import dm
p=json.loads((ROOT/'config/runtime_v79_plan.json').read_text());stage=json.loads((ROOT/'reports/v79_staging.json').read_text());audit=json.loads((ROOT/'reports/v79_content_audit.json').read_text());ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (78,79)];cape=next(x for x in gb.primitives if x['material']=='persona_cape60');sk=json.loads((ROOT/'reports/v79_model.json').read_text())['m_modelSkeleton'];frame=bind_world(sk)[sk['m_boneName'].index('root_motion')]@np.linalg.inv(gb.rest[gb.names['root_motion']]);native=(frame@np.c_[cape['positions'],np.ones(len(cape['positions']))].T).T[:,:3]
d=dm.load(str(Path(p['content'])/p['hero_dmx']));expected=collections.defaultdict(list)
for mesh in [e for e in d.elements if e.type=='DmeMesh' and e.name in ('DetachedShort72','PersonaCape60_Main','PersonaCape60_CollarBowTie')]:
 state=mesh['currentState'];pi=np.array(state['position$0Indices']);uv=np.array(state['texcoord$0']);ui=np.array(state['texcoord$0Indices']);pos=np.array(state['position$0'])*.0254
 for fs in mesh['faceSets']:
  for c in fs['faces']:
   if c>=0:expected[tuple(np.round(uv[ui[c]],5))].append(pos[pi[c]])
errors=[];uvkeys=np.array(list(expected));uvtree=cKDTree(uvkeys)
for uv,pos in zip(cape['uv'],native):
 key=tuple(np.round([uv[0],1-uv[1]],5));choices=expected.get(key)
 if choices is None:choices=expected.get(tuple(np.round(uv,5)))
 if choices is None:
  indices=uvtree.query_ball_point(np.array(key),.0015);indices+=uvtree.query_ball_point(uv,.0015);choices=[p for i in indices for p in expected[tuple(uvkeys[i])]]
 assert choices,key
 errors.append(float(np.linalg.norm(np.array(choices)-pos,axis=1).min()))
assert max(errors)<5e-6,max(errors)
for a in ga.primitives:
 if a['material']=='persona_cape60':continue
 b=next(x for x in gb.primitives if x['material']==a['material'] and len(x['faces'])==len(a['faces']));mapping=match(a,b);assert np.linalg.norm(a['positions']-b['positions'][mapping],axis=1).max()<5e-6
original=Gltf(ROOT/'reports/cape_transfer/dota_cape.gltf').primitives[0];distance,index=cKDTree(original['uv']).query(cape['uv']);parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts'];regions={}
for label,components in [('short',[0]),('long',[1,2])]:
 ids=[i for part in parts['dota_cape']['components'] if part['component'] in components for i in part['ids']];mask=(distance<.001)&np.isin(index,ids);tri=np.flatnonzero(mask[cape['faces']].all(1));assert len(tri)==(472 if label=='short' else 552);regions[label]={'triangle_indices':tri.tolist()}
manifest=json.loads((ROOT/'assets/compiled_review/v78_cape_editor.json').read_text());manifest.update(build=79,model_sha256=stage['payload_hashes'][p['hero_model']+'_c'],parts=regions,position_count=len(cape['positions']),index_count=len(cape['faces'])*3);manifest.pop('applied_layout',None);(ROOT/'assets/compiled_review/v79_cape_editor.json').write_text(json.dumps(manifest,indent=2));audit.update(compiled_cape_position_error_m=max(errors),protected_compiled_positions_unchanged=True);(ROOT/'reports/v79_content_audit.json').write_text(json.dumps(audit,indent=2));print('COMPILED79 verified',max(errors),'m; editor ready')
