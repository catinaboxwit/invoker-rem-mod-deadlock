"""Restore short physics from83 and balance only its animation attraction strength."""
import copy,json,shutil,hashlib
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from patch_kv5_numbers53 import patch,replace_block
from package_dmm import pack
from cloth_pose46 import Gltf
p=copy.deepcopy(json.loads((ROOT/'config/runtime_v83_plan.json').read_text()));p.update(version='0.1.0-runtime-test.87-short-goal-balance',base='staging/v83_compiled',payload='staging/v87_compiled',game=str(ROOT/'staging/v87_compiled'),compiled_physics_patch='reports/build87/physics_patch.json');(ROOT/'config/runtime_v87_plan.json').write_text(json.dumps(p,indent=2));base,payload=ROOT/p['base'],ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);name=p['hero_model']+'_c';old=(base/name).read_bytes();before=read(base/name,'PHYS');fe=before['m_pFeModel'];names=fe['m_CtrlName'];short=[];long=[]
for i,n in enumerate(names[fe['m_nStaticNodes']:fe['m_nFirstPositionDrivenNode']],fe['m_nStaticNodes']):
 if not n.startswith('$cloth_m1p'):continue
 (short if 10<=int(n.split('p')[-1])<=25 else long).append(i)
assert len(short)==12 and len(long)==16
fields=('flAnimationForceAttraction','flAnimationVertexAttraction');oldmax=max(fe['m_NodeIntegrator'][i][k] for i in short for k in fields);workingmax=max(fe['m_NodeIntegrator'][i][k] for i in long for k in fields);scale=workingmax/oldmax;assert 0<scale<.1;targets={};changes=[]
for i in short:
 for key in fields:
  value=fe['m_NodeIntegrator'][i][key]*scale;assert 0<value<=workingmax;targets[('m_pFeModel','m_NodeIntegrator',i,key)]=value;changes.append({'node':names[i],'key':key,'before':fe['m_NodeIntegrator'][i][key],'after':value})
blob=replace_block(old,b'PHYS',patch(dict(blocks(old)[1])[b'PHYS'],targets));(payload/name).write_bytes(blob);after=read(payload/name,'PHYS');af=after['m_pFeModel']
for key in fe:
 if key!='m_NodeIntegrator':assert fe[key]==af[key],key
for i,(a,b) in enumerate(zip(fe['m_NodeIntegrator'],af['m_NodeIntegrator'])):
 for key in a:
  if i in short and key in fields:assert abs(b[key]-a[key]*scale)<1e-6
  else:assert a[key]==b[key],(i,key)
assert {k:v for k,v in blocks(old)[1] if k!=b'PHYS'}=={k:v for k,v in blocks(blob)[1] if k!=b'PHYS'}
# Unlike86, the actual rendered mesh is once again bound to short cloth outputs.
g=Gltf(ROOT/'assets/compiled_review/v83_garments.gltf');cape=next(p for p in g.primitives if p['material']=='persona_cape60');manifest=json.loads((ROOT/'assets/compiled_review/v83_cape_editor.json').read_text());vertices=np.unique(cape['faces'][manifest['parts']['short']['triangle_indices']]);cloth_weights=np.array([sum(w for j,w in zip(cape['ids'][i],cape['weights'][i]) if 'cape_tail_b' in g.nodes[cape['joints'][j]]['name']) for i in vertices]);assert (cloth_weights>0).any();perturbed=g.rest.copy()
for n,i in g.names.items():
 if 'cape_tail_b' in str(n):perturbed[i,:3,3]+=[.1,.03,.04]
motion=float(np.linalg.norm(g.pose(cape,perturbed)[vertices]-g.pose(cape,g.rest)[vertices],axis=1).max());assert motion>.05
out=ROOT/'reports/build87';out.mkdir(exist_ok=True);(out/'physics_patch.json').write_text(json.dumps({'base_build':83,'static86_binding_not_carried_forward':True,'failed84_and85_changes_not_carried_forward':True,'long_max_goal_value':workingmax,'old_short_max_goal_value':oldmax,'short_goal_multiplier':scale,'changes':changes,'patches':[{'path':list(k),'value':v} for k,v in targets.items()],'native_stability_confirmed':False},indent=2));(ROOT/'reports/v87_physics.json').write_text(json.dumps(after,indent=2));(ROOT/'reports/v87_model.json').write_text(json.dumps(read(payload/name,'DATA'),indent=2));pack(payload,ROOT/'reports/v87_review.vpk')
stage={'passed':True,'base_build':83,'changed_resources':[name],'added_resources':[],'payload_hashes':{name:hashlib.sha256(blob).hexdigest()},'only_short_animation_attraction_values_changed':True,'short_dynamic_nodes_changed':12,'short_goal_multiplier':scale,'shorts_cloth_driven_again':True,'short_motion_for_displaced_cloth_outputs_m':motion,'all_other_physics_and_non_physics_blocks_exact83':True,'native_cloth_executed':False,'native_stability_confirmed':False};(ROOT/'reports/v87_staging.json').write_text(json.dumps(stage,indent=2));audit={**json.loads((ROOT/'reports/v83_content_audit.json').read_text()),**stage};audit['physics_block_byte_exact82']=False;(ROOT/'reports/v87_content_audit.json').write_text(json.dumps(audit,indent=2))
visual=json.loads((ROOT/'reports/v83_visual_review.json').read_text());visual.update(payload_hashes=stage['payload_hashes'],reused_build83_skeletal_views_after_non_phys_byte_proof=True);(ROOT/'reports/v87_visual_review.json').write_text(json.dumps(visual,indent=2));shutil.copy2(ROOT/'assets/compiled_review/v83_garments.gltf',ROOT/'assets/compiled_review/v87_garments.gltf');manifest.update(build=87,model_sha256=stage['payload_hashes'][name]);(ROOT/'assets/compiled_review/v87_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('BUILT87 short physics restored;24 attraction values scaled',scale,'; long and guards exact83; native test pending')
