"""Keep exact87 rendering/dynamics and install only isolated collision changes."""
import copy,json,shutil,hashlib,re,subprocess
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from inspect_secondary_motion import read,CLI
from kv3_resource_writer import blocks
from patch_kv5_numbers53 import patch,replace_block,decode_numbers
from package_dmm import pack
from diagnose_masks81 import contacts

p=json.loads((ROOT/'config/runtime_v88_plan.json').read_text());base,payload=ROOT/p['base'],ROOT/p['payload'];name=p['hero_model']+'_c'
old=(base/name).read_bytes();compiled=(Path(p['game'])/name).read_bytes()
ob=dict(blocks(old)[1])[b'PHYS'];cb=dict(blocks(compiled)[1])[b'PHYS']
before=decode_numbers(ob);raw=decode_numbers(cb);fe=before['m_pFeModel'];rf=raw['m_pFeModel'];wanted=copy.deepcopy(before);wf=wanted['m_pFeModel']
assert len(rf['m_BoxRigids'])==len(fe['m_BoxRigids'])+113
assert len(rf['m_CtrlName'])==len(fe['m_CtrlName']) and rf['m_CtrlName']==fe['m_CtrlName']
# Preserve stock collision hulls, including the opaque blobs omitted by JSON.
def blobs(resource):
    text=subprocess.check_output([str(CLI),'-i',str(resource),'-b','PHYS'],encoding='utf8')
    return re.findall(r'#\[(.*?)\]',text,re.S)
assert blobs(base/name)==blobs(Path(p['game'])/name),'opaque collision hull changed'
wf['m_BoxRigids']+=copy.deepcopy(rf['m_BoxRigids'][len(fe['m_BoxRigids']):])
SHORT_BODY,LEGACY_NONSHORT,SHORT_SEPARATOR=256,512,1024
for b in wf['m_BoxRigids'][len(fe['m_BoxRigids']):]:b['nCollisionMask']=SHORT_BODY
static=fe['m_nStaticNodes'];driven=fe['m_nFirstPositionDrivenNode'];leaves=fe['m_nNodeCount']-static;names=fe['m_CtrlName']
def group(i):
    n=names[i]
    if i>=driven:return 'output'
    if n.startswith('$cloth_m1p'):return 'short' if 10<=int(n.split('p')[-1])<=25 else 'long'
    if n.startswith('$cloth_m0p'):return 'ribbon'
    if n.startswith('$cloth_m2p'):return 'collar'
    return 'other'
short=[i for i in range(static,driven) if group(i)=='short'];long=[i for i in range(static,driven) if group(i)=='long']
assert len(short)==12 and len(long)==16
masks=wf['m_TreeCollisionMasks']
for i in range(static,fe['m_nNodeCount']):
    oldmask=fe['m_TreeCollisionMasks'][i-static];value=oldmask&~(SHORT_BODY|LEGACY_NONSHORT|SHORT_SEPARATOR)
    if group(i)=='short':value=(value&~64)|SHORT_BODY|SHORT_SEPARATOR
    elif oldmask&56:value|=LEGACY_NONSHORT
    if group(i) in ('ribbon','collar'):value&=~16
    masks[i-static]=value
for i,row in enumerate(fe['m_TreeChildren']):
    assert max(row['nChild'])<leaves+i
    masks[leaves+i]=masks[row['nChild'][0]]|masks[row['nChild'][1]]
for c in wf['m_TaperedCapsuleRigids']:
    if c['nCollisionMask']==56:c['nCollisionMask']=LEGACY_NONSHORT

def frame(pose):
    m=np.eye(4);m[:3,3]=np.array(pose[:3])*.0254;m[:3,:3]=Rotation.from_quat(pose[4:]).as_matrix();return m
frames=[frame(v) for v in fe['m_InitPose']]
newboxes=[]
for b in wf['m_BoxRigids'][len(fe['m_BoxRigids']):]:
    w=frames[b['nNode']]@frame(b['tmFrame2']);assert np.allclose(w[:3,:3],np.eye(3),atol=3e-6)
    newboxes.append((w[:3,3],np.array(b['vSize'])*.0254))
radius=max(fe['m_NodeCollisionRadii'][i-static]*.0254 for i in short);separator_rows=[]
for k,c in enumerate(wf['m_TaperedCapsuleRigids']):
    if fe['m_TaperedCapsuleRigids'][k]['nCollisionMask']!=16:continue
    endpoints=(frames[c['nNode']]@np.c_[np.array(c['vSphere'])[:,:3]*.0254,np.ones(2)].T).T[:,:3];a,b=endpoints
    samples=np.array([a+(b-a)*t for t in np.linspace(0,1,33)])
    minimum=np.inf
    for center,size in newboxes:
        delta=abs(samples-center)-size
        distance=np.linalg.norm(np.maximum(delta,0),axis=1)+np.minimum(delta.max(1),0)
        minimum=min(minimum,float(distance.min()))
    # Signed distance is 1-Lipschitz: subtract half sample spacing for a bound.
    lower=minimum-np.linalg.norm(b-a)/64
    required=2*radius+max(v[3] for v in c['vSphere'])*.0254+.002
    enabled=lower>=required
    if enabled:c['nCollisionMask']|=SHORT_SEPARATOR
    separator_rows.append({'index':k,'short_enabled':bool(enabled),'body_clearance_lower_bound_cm':float(lower*100),'minimum_required_cm':float(required*100),'reason':'room for short point between body and separator' if enabled else 'retain long-only: no safe short corridor here'})
assert sum(r['short_enabled'] for r in separator_rows)==30

# Restore exact binary floats from87, including masses and attraction; never use
# six-decimal CLI text for preserved dynamics. Added arrays come from the compiler.
targets={}
def collect(a,b,path=()):
    if isinstance(a,dict):
        assert a.keys()==b.keys(),path
        for k in a:collect(a[k],b[k],path+(k,))
    elif isinstance(a,list):
        assert len(a)==len(b),(path,len(a),len(b))
        for i,(x,y) in enumerate(zip(a,b)):collect(x,y,path+(i,))
    elif a!=b:
        assert isinstance(a,(int,float)) and isinstance(b,(int,float)),(path,a,b)
        targets[path]=b
collect(raw,wanted)
patched=patch(cb,targets);exact=decode_numbers(patched);assert exact==wanted
blob=replace_block(old,b'PHYS',patched)
assert {k:v for k,v in blocks(old)[1] if k!=b'PHYS'}=={k:v for k,v in blocks(blob)[1] if k!=b'PHYS'}
shutil.copytree(base,payload,dirs_exist_ok=True);(payload/name).write_bytes(blob)
af=exact['m_pFeModel']
for k in fe:
    if k not in ('m_BoxRigids','m_TaperedCapsuleRigids','m_TreeCollisionMasks'):assert af[k]==fe[k],k
assert af['m_BoxRigids'][:13]==fe['m_BoxRigids']
for a,b in zip(fe['m_TaperedCapsuleRigids'],af['m_TaperedCapsuleRigids']):assert {k:v for k,v in a.items() if k!='nCollisionMask'}=={k:v for k,v in b.items() if k!='nCollisionMask'}
# Prove every old collision membership remains the same except intended changes.
routing_changes=[]
for i in range(static,fe['m_nNodeCount']):
    om,nm=fe['m_TreeCollisionMasks'][i-static],af['m_TreeCollisionMasks'][i-static]
    for kind in ('m_BoxRigids','m_TaperedCapsuleRigids'):
        for k,(a,b) in enumerate(zip(fe[kind],af[kind])):
            oldhit,newhit=bool(om&a['nCollisionMask']),bool(nm&b['nCollisionMask'])
            if oldhit==newhit:continue
            allowed=(group(i)=='short' and ((kind=='m_BoxRigids' and a['nCollisionMask']==64) or (kind=='m_TaperedCapsuleRigids' and a['nCollisionMask'] in (16,56)))) or (group(i) in ('ribbon','collar') and kind=='m_TaperedCapsuleRigids' and a['nCollisionMask']==16)
            assert allowed,(names[i],kind,k,oldhit,newhit)
            routing_changes.append({'node':names[i],'group':group(i),'kind':kind,'guard':k,'before':oldhit,'after':newhit})
    if group(i)!='short':assert all(not nm&b['nCollisionMask'] for b in af['m_BoxRigids'][13:])
assert not any(r['group']=='long' for r in routing_changes)
hits=contacts(af,af['m_TreeCollisionMasks']);short_hits=[r for r in hits if r['node'] in [names[i] for i in short]]
assert not any(r['type']=='capsule' for r in short_hits),short_hits
assert all(r['guard']>=13 and r['penetration_cm']<2.5 for r in short_hits),short_hits
out=ROOT/'reports/build88'
(out/'physics_patch.json').write_text(json.dumps({'base_build':87,'compiled_physics_source':str(Path(p['game'])/name),'patches':[{'path':list(k),'value':v} for k,v in targets.items()],'short_body_bit':SHORT_BODY,'legacy_nonshort_body_bit':LEGACY_NONSHORT,'short_separator_bit':SHORT_SEPARATOR,'separators':separator_rows,'effective_membership_changes':routing_changes,'initial_short_contacts':short_hits,'native_stability_confirmed':False},indent=2))
(ROOT/'reports/v88_physics.json').write_text(json.dumps(read(payload/name,'PHYS'),indent=2));(ROOT/'reports/v88_model.json').write_text(json.dumps(read(payload/name,'DATA'),indent=2));pack(payload,ROOT/'reports/v88_review.vpk')
stage={'passed':True,'base_build':87,'changed_resources':[name],'added_resources':[],'payload_hashes':{name:hashlib.sha256(blob).hexdigest()},'non_physics_resource_blocks_byte_exact87':True,'all_dynamics_cages_positions_skinning_mass_attraction_exact_binary87':True,'long_effective_collision_membership_and_guard_geometry_exact87':True,'floor_exact87':True,'original_back_boxes_geometry_exact87':True,'new_short_only_body_boxes':113,'short_facing_separators_enabled':30,'unsafe_short_facing_separators_skipped':2,'short_initial_separator_contacts':0,'short_initial_body_contact_count':len(short_hits),'all_existing_non_target_memberships_preserved':True,'all_other_resources_byte_exact87':True,'native_cloth_executed':False,'native_stability_confirmed':False}
(ROOT/'reports/v88_staging.json').write_text(json.dumps(stage,indent=2))
audit={**json.loads((ROOT/'reports/v87_content_audit.json').read_text()),**stage}
for k in ('only_short_animation_attraction_values_changed','all_other_physics_and_non_physics_blocks_exact83','physics_block_byte_exact82'):audit[k]=False
(ROOT/'reports/v88_content_audit.json').write_text(json.dumps(audit,indent=2))
visual=json.loads((ROOT/'reports/v87_visual_review.json').read_text());visual.update(payload_hashes=stage['payload_hashes'],reused_build87_skeletal_views_after_non_phys_byte_proof=True,native_cloth_executed=False)
(ROOT/'reports/v88_visual_review.json').write_text(json.dumps(visual,indent=2));shutil.copy2(ROOT/'assets/compiled_review/v87_garments.gltf',ROOT/'assets/compiled_review/v88_garments.gltf');manifest=json.loads((ROOT/'assets/compiled_review/v87_cape_editor.json').read_text());manifest.update(build=88,model_sha256=stage['payload_hashes'][name]);(ROOT/'assets/compiled_review/v88_cape_editor.json').write_text(json.dumps(manifest,indent=2))
print('STAGED88:113 short-only shirt boxes;30 safe short-facing separators; long dynamics/contacts exact87; initial short body contacts',len(short_hits))
