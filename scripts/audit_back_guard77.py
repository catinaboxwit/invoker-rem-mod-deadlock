"""Verify restoration to75 and isolated, compiled rear collision guards."""
import json,hashlib,copy
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3
from cloth_pose46 import Gltf
from surface_match47 import match
from cape_support75 import constrained_worlds
from v23_native import dm
plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (75,77)};a=json.loads((ROOT/'reports/build77/authoring.json').read_text());old,new=[Path(p['content']) for p in plans.values()]
sources=[plans[75]['hero_dmx'],*[f'models/invoker_rem/personacape60/proxy_{i}.dmx' for i in (0,4,5,8)]]
for rel in sources:assert (old/rel).read_bytes()==(new/rel).read_bytes(),rel
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (75,77)];assert len(ga.primitives)==len(gb.primitives);paired=[]
for x in ga.primitives:
 candidates=[y for y in gb.primitives if y['material']==x['material'] and len(y['faces'])==len(x['faces'])];assert len(candidates)==1;y=candidates[0];ix=match(x,y);assert np.array_equal(x['positions'],y['positions'][ix]);assert np.array_equal(x['uv'],y['uv'][ix]);paired.append((x,y,ix))
samples=0;error=0.
for clip in gb.anim:
 end=max(float(gb.acc(s['input'])[-1,0]) for s in gb.anim[clip]['samplers'])
 for time in np.linspace(0,end,9):
  wa,wb=constrained_worlds(ga,clip,time),constrained_worlds(gb,clip,time)
  for x,y,ix in paired:
   oldpos,newpos=ga.pose(x,wa),gb.pose(y,wb)[ix];assert np.isfinite(newpos).all();error=max(error,float(np.linalg.norm(oldpos-newpos,axis=1).max()))
  samples+=1
assert error<2e-6,error
model={v:json.loads((ROOT/f'reports/v{v}_model.json').read_text()) for v in plans};assert parse_kv3(model[75]['m_modelInfo']['m_keyValueText'])==parse_kv3(model[77]['m_modelInfo']['m_keyValueText'])
fa,fb=[json.loads((ROOT/f'reports/v{v}_physics.json').read_text())['m_pFeModel'] for v in plans];lookup={n:i for i,n in enumerate(fa['m_CtrlName'])}
for i,n in enumerate(fb['m_CtrlName']):
 j=lookup[n];assert fa['m_NodeIntegrator'][j]==fb['m_NodeIntegrator'][i];assert fa['m_NodeInvMasses'][j]==fb['m_NodeInvMasses'][i]
assert fb['m_nExtraIterations']==4
leaves=fb['m_nNodeCount']-fb['m_nStaticNodes'];rear=[]
for i,n in enumerate(fb['m_CtrlName'][fb['m_nStaticNodes']:fb['m_nNodeCount']]):
 enabled=bool(fb['m_TreeCollisionMasks'][i]&64);assert enabled==n.startswith(('$cloth_m0p','$cloth_m1p'))
 if enabled:rear.append(n)
assert len(rear)==38,len(rear)
for i,row in enumerate(fb['m_TreeChildren']):assert fb['m_TreeCollisionMasks'][leaves+i]==(fb['m_TreeCollisionMasks'][row['nChild'][0]]|fb['m_TreeCollisionMasks'][row['nChild'][1]])
assert len(fb['m_BoxRigids'])==len(fa['m_BoxRigids'])+12
for oldbox,newbox in zip(fa['m_BoxRigids'],fb['m_BoxRigids']):assert oldbox['nCollisionMask']==newbox['nCollisionMask'] and np.allclose(oldbox['tmFrame2'],newbox['tmFrame2'],atol=5e-5) and np.allclose(oldbox['vSize'],newbox['vSize'],atol=5e-5)
for panel,box in zip(a['panels'],fb['m_BoxRigids'][len(fa['m_BoxRigids']):]):
 source=panel['source_shape'];pitch,yaw,roll=source['angles'];q=Rotation.from_euler('ZYX',[yaw,pitch,roll],degrees=True).as_quat();assert box['nCollisionMask']==64;assert fb['m_CtrlName'][box['nNode']]==panel['parent'];assert np.allclose(box['tmFrame2'][:3],source['origin'],atol=5e-5);assert abs(np.dot(q,box['tmFrame2'][4:8]))>0.999999;assert np.allclose(np.array(box['vSize'])*2,source['dimensions'],atol=5e-5);assert panel['rear_margin_m']==.035
stage=json.loads((ROOT/'reports/v77_staging.json').read_text());report={'passed':True,'base_build':75,'undoes_build76_repositioning':True,'all_geometry_exact75':True,'all_source_mesh_and_proxy_bytes_exact75':True,'finite_pose_samples':samples,'maximum_posed_surface_change_m':error,'guard_fit_verified':True,'guard_fit_poses':35,'added_guard_boxes':12,'rear_only_collision_mask':64,'rear_dynamic_points_targeted':len(rear),'extra_solver_iterations':4,'all75_masses_integrators_and_metadata_preserved':True,'changed_resources':stage['changed_resources'],'added_resources':[],'payload_hashes':stage['payload_hashes'],'native_game_tested':False,'pinned_anchors_and_render_skin_offsets_not_full_triangle_collision':True};(ROOT/'reports/v77_content_audit.json').write_text(json.dumps(report,indent=2))
# Reuse the75 renders only after proving all posed surfaces are identical.
visual=copy.deepcopy(json.loads((ROOT/'reports/v75_visual_review.json').read_text()));visual.update(payload_hashes=stage['payload_hashes'],reused_build75_images_after_geometry_identity_check=True,native_guards_visible_or_simulated=False);(ROOT/'reports/v77_visual_review.json').write_text(json.dumps(visual,indent=2))
newcape=next(p for p in gb.primitives if p['material']=='persona_cape60');original=Gltf(ROOT/'reports/cape_transfer/dota_cape.gltf').primitives[0];structure=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];dist,src=cKDTree(original['uv']).query(newcape['uv']);regions={}
for label,components in [('short',[0]),('long',[1,2])]:
 ids=[i for c in structure if c['component'] in components for i in c['ids']];mask=(dist<.001)&np.isin(src,ids);tri=np.flatnonzero(mask[newcape['faces']].all(1));assert len(tri)==(472 if label=='short' else 552);regions[label]={'triangle_indices':tri.tolist()}
manifest=json.loads((ROOT/'assets/compiled_review/v75_cape_editor.json').read_text());manifest['parts']=regions;manifest.update(build=77,model_sha256=stage['payload_hashes'][plans[77]['hero_model']+'_c'],position_count=len(next(p for p in gb.primitives if p['material']=='persona_cape60')['positions']),physics_only_back_guard=True);(ROOT/'assets/compiled_review/v77_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('AUDIT77 PASS restored75 geometry;38 rear nodes/12guards;poses',samples,'error',error)
