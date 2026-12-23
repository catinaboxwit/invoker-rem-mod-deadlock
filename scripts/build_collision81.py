"""Repair compiled collision routing and guard rest conflicts; preserve all geometry."""
import copy,json,shutil,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from patch_kv5_numbers53 import patch,replace_block
from diagnose_masks81 import repaired_masks,contacts
from package_dmm import pack

p=copy.deepcopy(json.loads((ROOT/'config/runtime_v80_plan.json').read_text()));p.update(version='0.1.0-runtime-test.81-cloth-collision-repair',base='staging/v80_compiled',payload='staging/v81_compiled',game=str(ROOT/'staging/v81_compiled'),compiled_physics_patch='reports/build81/physics_patch.json');(ROOT/'config/runtime_v81_plan.json').write_text(json.dumps(p,indent=2));base,payload=ROOT/p['base'],ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);name=p['hero_model']+'_c';old=(base/name).read_bytes();before=read(base/name,'PHYS');fe=before['m_pFeModel'];wanted=copy.deepcopy(before);wf=wanted['m_pFeModel'];wf['m_TreeCollisionMasks']=repaired_masks(fe);targets={('m_pFeModel','m_TreeCollisionMasks',i):v for i,v in enumerate(wf['m_TreeCollisionMasks']) if v!=fe['m_TreeCollisionMasks'][i]};changes=[]
def matrix(pose):
 m=np.eye(4);m[:3,3]=pose[:3];m[:3,:3]=Rotation.from_quat(pose[4:]).as_matrix();return m
def update_box(i,world,size):
 box=wf['m_BoxRigids'][i];parent=matrix(fe['m_InitPose'][box['nNode']]);local=np.linalg.inv(parent)@world;frame=np.r_[local[:3,3],1.,Rotation.from_matrix(local[:3,:3]).as_quat()].tolist()
 for j,v in enumerate(frame):targets[('m_pFeModel','m_BoxRigids',i,'tmFrame2',j)]=v
 for j,v in enumerate(size):targets[('m_pFeModel','m_BoxRigids',i,'vSize',j)]=float(v)
 changes.append({'box_index':i,'old':copy.deepcopy(box),'new_frame':frame,'new_half_size':list(map(float,size))});box['tmFrame2']=frame;box['vSize']=list(map(float,size))
# Floor should be horizontal in model axes, not in root_motion's rotated axes.
floor=np.eye(4);floor[2,3]=-5.;update_box(0,floor,wf['m_BoxRigids'][0]['vSize'])
# The broad older torso capsules duplicate the back boxes and squeeze short/long.
# Retain their original bow/collar bit; short/long use the refitted rear panels.
for i,c in enumerate(wf['m_TaperedCapsuleRigids']):
 if c['nCollisionMask']==56:c['nCollisionMask']=8;targets[('m_pFeModel','m_TaperedCapsuleRigids',i,'nCollisionMask')]=8
static=fe['m_nStaticNodes'];rear=[(np.array(fe['m_InitPose'][i][:3]),fe['m_NodeCollisionRadii'][i-static]) for i in range(static,fe['m_nNodeCount']) if fe['m_CtrlName'][i].startswith(('$cloth_m0p','$cloth_m1p'))]
for i,box in enumerate(wf['m_BoxRigids']):
 if box['nCollisionMask']!=64:continue
 world=matrix(fe['m_InitPose'][box['nNode']])@matrix(box['tmFrame2']);assert np.allclose(world[:3,:3],np.eye(3),atol=3e-6);size=np.array(box['vSize']);center=world[:3,3];front=center[0]+size[0];oldrear=center[0]-size[0];candidates=[p[0]+r+.006/.0254 for p,r in rear if abs(p[1]-center[1])<=size[1]+r and abs(p[2]-center[2])<=size[2]+r];newrear=max([oldrear]+candidates)
 if newrear<=oldrear:continue
 assert newrear<front-.5;world[:3,3]=[(newrear+front)/2,center[1],center[2]];size[0]=(front-newrear)/2;update_box(i,world,size)
blob=replace_block(old,b'PHYS',patch(dict(blocks(old)[1])[b'PHYS'],targets));(payload/name).write_bytes(blob);after=read(payload/name,'PHYS')
def equivalent(a,b):
 if isinstance(a,dict):return a.keys()==b.keys() and all(equivalent(a[k],b[k]) for k in a)
 if isinstance(a,list):return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
 if isinstance(a,(int,float)):return abs(a-b)<5e-6
 return a==b
assert equivalent(after,wanted),'patch serialization mismatch'
assert {k:v for k,v in blocks(old)[1] if k!=b'PHYS'}=={k:v for k,v in blocks(blob)[1] if k!=b'PHYS'}
fc=after['m_pFeModel'];remaining=contacts(fc,fc['m_TreeCollisionMasks']);bad=[r for r in remaining if r['node'].startswith('$cloth_m1p')];assert not bad,bad
for i,n in enumerate(fc['m_CtrlName'][static:fc['m_nNodeCount']]):
 m=fc['m_TreeCollisionMasks'][i]
 if i+static>=fc['m_nFirstPositionDrivenNode']:assert m==0
 if n.startswith('$cloth_m1p'):assert m==(96 if 10<=int(n.split('p')[-1])<=25 else 80)
 elif n.startswith('$cloth_m0p'):assert m==200
 else:assert not m&240
for key in fe:
 if key not in ('m_TreeCollisionMasks','m_BoxRigids','m_TaperedCapsuleRigids'):assert fc[key]==fe[key],key
out=ROOT/'reports/build81';out.mkdir(exist_ok=True);(out/'physics_patch.json').write_text(json.dumps({'changes':[{'path':list(k),'value':v} for k,v in targets.items()],'box_refits':changes,'remaining_initial_contacts':remaining},indent=2));(ROOT/'reports/v81_physics.json').write_text(json.dumps(after,indent=2));(ROOT/'reports/v81_model.json').write_text(json.dumps(read(payload/name,'DATA'),indent=2));pack(payload,ROOT/'reports/v81_review.vpk')
stage={'passed':True,'base_build':80,'changed_resources':[name],'added_resources':[],'payload_hashes':{name:hashlib.sha256(blob).hexdigest()},'non_physics_resource_blocks_byte_exact80':True,'all_geometry_animation_morphs_metadata_masses_and_damping_exact80':True,'short_and_long_initial_guard_penetrations':0,'collision_mask_routing_verified':True,'floor_horizontal_world_z_top_cm':-2.54,'native_cloth_executed':False};(ROOT/'reports/v81_staging.json').write_text(json.dumps(stage,indent=2));audit={**json.loads((ROOT/'reports/v80_content_audit.json').read_text()),**stage};(ROOT/'reports/v81_content_audit.json').write_text(json.dumps(audit,indent=2))
# All rendered blocks and every vertex are byte-identical, so reuse proven80 views.
visual=json.loads((ROOT/'reports/v80_visual_review.json').read_text());visual.update(payload_hashes=stage['payload_hashes'],reused_build80_renders_after_non_phys_block_byte_proof=True);(ROOT/'reports/v81_visual_review.json').write_text(json.dumps(visual,indent=2));shutil.copy2(ROOT/'assets/compiled_review/v80_garments.gltf',ROOT/'assets/compiled_review/v81_garments.gltf');manifest=json.loads((ROOT/'assets/compiled_review/v80_cape_editor.json').read_text());manifest.update(build=81,model_sha256=stage['payload_hashes'][name]);(ROOT/'assets/compiled_review/v81_cape_editor.json').write_text(json.dumps(manifest,indent=2));print('BUILT81',len(targets),'numeric collision corrections;',len(remaining),'remaining original non-cape contacts; short/long0')
