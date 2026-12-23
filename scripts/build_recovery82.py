"""Recover validated-in-game80 behavior; isolate a single short collision bit."""
import copy,json,shutil,hashlib
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from patch_kv5_numbers53 import patch,replace_block
from package_dmm import pack

p=copy.deepcopy(json.loads((ROOT/'config/runtime_v80_plan.json').read_text()));p.update(version='0.1.0-runtime-test.82-short-separator-isolation',base='staging/v80_compiled',payload='staging/v82_compiled',game=str(ROOT/'staging/v82_compiled'),compiled_physics_patch='reports/build82/physics_patch.json');(ROOT/'config/runtime_v82_plan.json').write_text(json.dumps(p,indent=2));base,payload=ROOT/p['base'],ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);name=p['hero_model']+'_c';old=(base/name).read_bytes();before=read(base/name,'PHYS');fe=before['m_pFeModel'];wanted=copy.deepcopy(before);masks=wanted['m_pFeModel']['m_TreeCollisionMasks'];static=fe['m_nStaticNodes'];leaves=fe['m_nNodeCount']-static;changes=[]
for i,n in enumerate(fe['m_CtrlName'][static:fe['m_nFirstPositionDrivenNode']],static):
 if not n.startswith('$cloth_m1p'):continue
 if not 10<=int(n.split('p')[-1])<=25:continue
 k=i-static;oldmask=masks[k];masks[k]=oldmask&~16;assert oldmask^masks[k]==16
 changes.append({'node':n,'leaf':k,'before':oldmask,'after':masks[k]})
assert len(changes)==12
for i,row in enumerate(fe['m_TreeChildren']):
 assert max(row['nChild'])<leaves+i
 masks[leaves+i]=masks[row['nChild'][0]]|masks[row['nChild'][1]]
targets={('m_pFeModel','m_TreeCollisionMasks',i):v for i,v in enumerate(masks) if v!=fe['m_TreeCollisionMasks'][i]};blob=replace_block(old,b'PHYS',patch(dict(blocks(old)[1])[b'PHYS'],targets));(payload/name).write_bytes(blob);after=read(payload/name,'PHYS');assert after==wanted
assert {k:v for k,v in blocks(old)[1] if k!=b'PHYS'}=={k:v for k,v in blocks(blob)[1] if k!=b'PHYS'}
whitelist={r['leaf'] for r in changes}
for i,n in enumerate(fe['m_CtrlName'][static:fe['m_nNodeCount']]):
 if i not in whitelist:assert masks[i]==fe['m_TreeCollisionMasks'][i],n
for r in changes:
 a,b=r['before'],r['after'];assert not b&16 and b&32 and b&64
 assert all(bool(a&m)==bool(b&m) for m in (56,63,64,128,176)),r
for key in fe:
 if key!='m_TreeCollisionMasks':assert after['m_pFeModel'][key]==fe[key],key
out=ROOT/'reports/build82';out.mkdir(exist_ok=True);(out/'physics_patch.json').write_text(json.dumps({'base_build':80,'regressed_build81_fully_discarded':True,'short_leaf_changes':changes,'patches':[{'path':list(k),'value':v} for k,v in targets.items()],'native_physics_tested':False},indent=2));(ROOT/'reports/v82_physics.json').write_text(json.dumps(after,indent=2));(ROOT/'reports/v82_model.json').write_text(json.dumps(read(payload/name,'DATA'),indent=2));pack(payload,ROOT/'reports/v82_review.vpk')
stage={'passed':True,'base_build':80,'changed_resources':[name],'added_resources':[],'payload_hashes':{name:hashlib.sha256(blob).hexdigest()},'non_physics_resource_blocks_byte_exact80':True,'all_physics_except_short_collision_bit_and_ancestor_masks_exact80':True,'all_long_nodes_guards_floor_masses_integrators_and_output_masks_exact80':True,'short_body_floor_capelet_mask_membership_preserved80':True,'short_simulation_points_changed':12,'native_cloth_executed':False};(ROOT/'reports/v82_staging.json').write_text(json.dumps(stage,indent=2));audit={**json.loads((ROOT/'reports/v80_content_audit.json').read_text()),**stage};(ROOT/'reports/v82_content_audit.json').write_text(json.dumps(audit,indent=2))
visual=json.loads((ROOT/'reports/v80_visual_review.json').read_text());visual.update(payload_hashes=stage['payload_hashes'],reused_build80_renders_after_non_phys_block_byte_proof=True);(ROOT/'reports/v82_visual_review.json').write_text(json.dumps(visual,indent=2));shutil.copy2(ROOT/'assets/compiled_review/v80_garments.gltf',ROOT/'assets/compiled_review/v82_garments.gltf');manifest=json.loads((ROOT/'assets/compiled_review/v80_cape_editor.json').read_text());manifest.update(build=82,model_sha256=stage['payload_hashes'][name]);(ROOT/'assets/compiled_review/v82_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('BUILT82',len(changes),'short leaves;',len(targets),'total leaves/ancestors changed; all guards and long physics exact80')
