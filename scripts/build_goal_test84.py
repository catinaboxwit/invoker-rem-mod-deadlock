"""Isolate short-cloth output-to-goal dependencies without changing rest targets."""
import copy,json,shutil,hashlib,collections
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from patch_kv5_numbers53 import patch,replace_block
from package_dmm import pack
from cloth_pose46 import Gltf
from cape_support75 import constrained_worlds

p=copy.deepcopy(json.loads((ROOT/'config/runtime_v83_plan.json').read_text()));p.update(version='0.1.0-runtime-test.84-short-goal-driver-test',base='staging/v83_compiled',payload='staging/v84_compiled',game=str(ROOT/'staging/v84_compiled'),compiled_physics_patch='reports/build84/physics_patch.json');(ROOT/'config/runtime_v84_plan.json').write_text(json.dumps(p,indent=2));base,payload=ROOT/p['base'],ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);name=p['hero_model']+'_c';old=(base/name).read_bytes();before=read(base/name,'PHYS');fe=before['m_pFeModel'];wanted=copy.deepcopy(before);wf=wanted['m_pFeModel'];names=fe['m_CtrlName'];target=names.index('spine_3');targets={};changes=[]
def matrix(pose):
 m=np.eye(4);m[:3,3]=pose[:3];m[:3,:3]=Rotation.from_quat(pose[4:]).as_matrix();return m
frames=[matrix(p) for p in fe['m_InitPose']];adj=collections.defaultdict(set)
for r in fe['m_Rods']:
 a,b=r['nNode'];adj[a].add(b);adj[b].add(a)
for i,row in enumerate(wf['m_CtrlSoftOffsets']):
 parent,child=row['nCtrlParent'],row['nCtrlChild']
 if not names[child].startswith('$cloth_m1p') or not 10<=int(names[child].split('p')[-1])<=25:continue
 if names[parent] not in ('iv_cloth_dota_cape_tail_b_0_l','iv_cloth_dota_cape_tail_b_0_r'):continue
 original=copy.deepcopy(row);world=frames[parent]@np.r_[row['vOffset'],1.];offset=(np.linalg.inv(frames[target])@world)[:3];rest_error=float(np.linalg.norm((frames[target]@np.r_[offset,1])[:3]-world[:3]));assert rest_error<1e-8
 basis=next(b for b in fe['m_NodeBases'] if b['nNode']==parent);deps={basis[k] for k in ('nNodeX0','nNodeX1','nNodeY0','nNodeY1')};assert adj[child]&deps
 row['nCtrlParent']=target;row['vOffset']=offset.tolist();targets[('m_pFeModel','m_CtrlSoftOffsets',i,'nCtrlParent')]=target
 for j,v in enumerate(offset):targets[('m_pFeModel','m_CtrlSoftOffsets',i,'vOffset',j)]=float(v)
 changes.append({'record':i,'child':names[child],'old_parent':names[parent],'new_parent':'spine_3','old':original,'new':copy.deepcopy(row),'rest_target_error_inches':rest_error,'rod_dependency_nodes':[names[n] for n in sorted(adj[child]&deps)]})
assert len(changes)==8
blob=replace_block(old,b'PHYS',patch(dict(blocks(old)[1])[b'PHYS'],targets));(payload/name).write_bytes(blob);after=read(payload/name,'PHYS');af=after['m_pFeModel'];changed_indices={r['record'] for r in changes}
for key in fe:
 if key!='m_CtrlSoftOffsets':assert af[key]==fe[key],key
for i,(a,b) in enumerate(zip(fe['m_CtrlSoftOffsets'],af['m_CtrlSoftOffsets'])):
 if i not in changed_indices:assert a==b
 else:
  assert b['nCtrlParent']==target and a['nCtrlChild']==b['nCtrlChild'] and a['flAlpha']==b['flAlpha'];assert np.linalg.norm((frames[a['nCtrlParent']]@np.r_[a['vOffset'],1])-(frames[target]@np.r_[b['vOffset'],1]))<2e-6
assert {k:v for k,v in blocks(old)[1] if k!=b'PHYS'}=={k:v for k,v in blocks(blob)[1] if k!=b'PHYS'}
# FK comparison is not a cloth simulation: establishes that the incoming idle
# animation has no short-bone loop discontinuity, and goal restargeting agrees
# until the output bone is displaced by simulation.
g=Gltf(ROOT/'assets/compiled_review/v83_garments.gltf');anim=g.anim['weapon_stand_idle'];end=max(float(g.acc(s['input'])[-1,0]) for s in anim['samplers']);local_variation={}
for c in anim['channels']:
 n=g.nodes[c['target']['node']].get('name','')
 if 'tail_b' in n:
  values=g.acc(anim['samplers'][c['sampler']]['output']);local_variation[n+':'+c['target']['path']]=float(np.ptp(values,axis=0).max())
assert max(local_variation.values())<1e-5
out=ROOT/'reports/build84';out.mkdir(exist_ok=True);(out/'physics_patch.json').write_text(json.dumps({'base_build':83,'hypothesis':'short cage goals reference an output bone derived from rod-coupled short cage points; test torso-only goals','confirmed_native_cause':False,'changes':changes,'patches':[{'path':list(k),'value':v} for k,v in targets.items()],'idle_duration_s':end,'idle_short_local_track_max_variation':local_variation,'native_physics_tested':False},indent=2));(ROOT/'reports/v84_physics.json').write_text(json.dumps(after,indent=2));(ROOT/'reports/v84_model.json').write_text(json.dumps(read(payload/name,'DATA'),indent=2));pack(payload,ROOT/'reports/v84_review.vpk')
stage={'passed':True,'base_build':83,'changed_resources':[name],'added_resources':[],'payload_hashes':{name:hashlib.sha256(blob).hexdigest()},'only_eight_short_goal_driver_records_changed':True,'short_goal_rest_targets_preserved':True,'all_meshes_collision_settings_weights_masses_and_damping_exact83':True,'non_physics_resource_blocks_byte_exact83':True,'native_cloth_executed':False,'confirmed_native_cause':False};(ROOT/'reports/v84_staging.json').write_text(json.dumps(stage,indent=2));audit={**json.loads((ROOT/'reports/v83_content_audit.json').read_text()),**stage};audit['physics_block_byte_exact82']=False;(ROOT/'reports/v84_content_audit.json').write_text(json.dumps(audit,indent=2))
visual=json.loads((ROOT/'reports/v83_visual_review.json').read_text());visual.update(payload_hashes=stage['payload_hashes'],reused_build83_renders_after_non_phys_block_byte_proof=True);(ROOT/'reports/v84_visual_review.json').write_text(json.dumps(visual,indent=2));shutil.copy2(ROOT/'assets/compiled_review/v83_garments.gltf',ROOT/'assets/compiled_review/v84_garments.gltf');manifest=json.loads((ROOT/'assets/compiled_review/v83_cape_editor.json').read_text());manifest.update(build=84,model_sha256=stage['payload_hashes'][name]);(ROOT/'assets/compiled_review/v84_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('BUILT84',len(changes),'goal refs;',len(targets),'numeric fields; rest targets preserved; native cause unconfirmed')
