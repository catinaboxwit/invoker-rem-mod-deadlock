"""Limit compression on short-only spring links; retain Build83 settings otherwise."""
import copy,json,hashlib,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from patch_kv5_numbers53 import patch,replace_block
from package_dmm import pack
p=copy.deepcopy(json.loads((ROOT/'config/runtime_v83_plan.json').read_text()));p.update(version='0.1.0-runtime-test.85-short-compression-limit',base='staging/v83_compiled',payload='staging/v85_compiled',game=str(ROOT/'staging/v85_compiled'),compiled_physics_patch='reports/build85/physics_patch.json');(ROOT/'config/runtime_v85_plan.json').write_text(json.dumps(p,indent=2));base,payload=ROOT/p['base'],ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);name=p['hero_model']+'_c';old=(base/name).read_bytes();before=read(base/name,'PHYS');fe=before['m_pFeModel'];names=fe['m_CtrlName'];short={i for i,n in enumerate(names) if n.startswith('$cloth_m1p') and 10<=int(n.split('p')[-1])<=25};target_rows={};pairs={};targets={};changes=[]
for i,row in enumerate(fe['m_Rods']):
 a,b=row['nNode']
 if not ({a,b}&short):continue
 assert {a,b}<=short
 pair=tuple(sorted([a,b]));assert pair not in pairs
 value=.97*row['flMaxDist'];assert value>row['flMinDist'];pairs[pair]=value;target_rows[i]=value;targets[('m_pFeModel','m_Rods',i,'flMinDist')]=value;changes.append({'scalar_rod':i,'nodes':[names[a],names[b]],'before_min':row['flMinDist'],'after_min':value,'max_unchanged':row['flMaxDist'],'before_allowed_compression_percent':100*(1-row['flMinDist']/row['flMaxDist']),'after_allowed_compression_percent':3})
assert len(pairs)==38
simd=[]
for i,row in enumerate(fe['m_SimdRods']):
 for lane in range(4):
  pair=tuple(sorted([row['nNode'][0][lane],row['nNode'][1][lane]]))
  if pair not in pairs:continue
  targets[('m_pFeModel','m_SimdRods',i,'f4MinDist',lane)]=pairs[pair];simd.append((i,lane,pair))
assert len(simd)==38 and {r[2] for r in simd}==set(pairs)
blob=replace_block(old,b'PHYS',patch(dict(blocks(old)[1])[b'PHYS'],targets));(payload/name).write_bytes(blob);after=read(payload/name,'PHYS');af=after['m_pFeModel'];changed_simd={(i,j) for i,j,p in simd}
for key in fe:
 if key not in ('m_Rods','m_SimdRods'):assert af[key]==fe[key],key
for i,(a,b) in enumerate(zip(fe['m_Rods'],af['m_Rods'])):
 for key in a:
  if key=='flMinDist' and i in target_rows:assert abs(b[key]-target_rows[i])<2e-6
  else:assert a[key]==b[key],(i,key)
for i,(a,b) in enumerate(zip(fe['m_SimdRods'],af['m_SimdRods'])):
 for key in a:
  if key=='f4MinDist':
   for lane in range(4):
    if (i,lane) in changed_simd:assert abs(b[key][lane]-.97*b['f4MaxDist'][lane])<2e-6
    else:assert a[key][lane]==b[key][lane]
  else:assert a[key]==b[key]
pose=np.array(fe['m_InitPose'])[:,:3]
for i,value in target_rows.items():
 a,b=af['m_Rods'][i]['nNode'];distance=float(np.linalg.norm(pose[a]-pose[b]));assert value<=distance+2e-6 and distance<=af['m_Rods'][i]['flMaxDist']+2e-6
assert {k:v for k,v in blocks(old)[1] if k!=b'PHYS'}=={k:v for k,v in blocks(blob)[1] if k!=b'PHYS'}
out=ROOT/'reports/build85';out.mkdir(exist_ok=True);(out/'physics_patch.json').write_text(json.dumps({'base_build':83,'failed_build84_goal_changes_discarded':True,'short_links':changes,'simd_lanes':[[i,j,list(pair)] for i,j,pair in simd],'patches':[{'path':list(k),'value':v} for k,v in targets.items()],'native_cause_confirmed':False},indent=2));(ROOT/'reports/v85_physics.json').write_text(json.dumps(after,indent=2));(ROOT/'reports/v85_model.json').write_text(json.dumps(read(payload/name,'DATA'),indent=2));pack(payload,ROOT/'reports/v85_review.vpk')
stage={'passed':True,'base_build':83,'changed_resources':[name],'added_resources':[],'payload_hashes':{name:hashlib.sha256(blob).hexdigest()},'only_short_compression_minimums_changed':True,'short_scalar_and_simd_links_changed':[38,38],'all_other_physics_and_non_physics_blocks_exact83':True,'rest_cage_still_satisfies_link_limits':True,'native_cloth_executed':False,'native_cause_confirmed':False};(ROOT/'reports/v85_staging.json').write_text(json.dumps(stage,indent=2));audit={**json.loads((ROOT/'reports/v83_content_audit.json').read_text()),**stage};audit['physics_block_byte_exact82']=False;(ROOT/'reports/v85_content_audit.json').write_text(json.dumps(audit,indent=2))
visual=json.loads((ROOT/'reports/v83_visual_review.json').read_text());visual.update(payload_hashes=stage['payload_hashes'],reused_build83_renders_after_non_phys_block_byte_proof=True);(ROOT/'reports/v85_visual_review.json').write_text(json.dumps(visual,indent=2));shutil.copy2(ROOT/'assets/compiled_review/v83_garments.gltf',ROOT/'assets/compiled_review/v85_garments.gltf');manifest=json.loads((ROOT/'assets/compiled_review/v83_cape_editor.json').read_text());manifest.update(build=85,model_sha256=stage['payload_hashes'][name]);(ROOT/'assets/compiled_review/v85_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('BUILT85 38 short-only links +38 SIMD lanes; max compression3%; rest unchanged; native test pending')
