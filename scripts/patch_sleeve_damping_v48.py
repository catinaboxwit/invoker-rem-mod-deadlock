"""Enforce sleeve damping in native PHYS; CSDK drops the painted drag field."""
import copy,json,shutil
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from patch_kv5_numbers48 import patch,replace_block
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v48_plan.json').read_text());name=p['hero_model']+'_c';game=Path(p['game'])/name;blob=game.read_bytes();physics=read(game,'PHYS');f=physics['m_pFeModel'];targets={};names=[]
for i,n in enumerate(f['m_CtrlName']):
    if n.startswith('iv_cloth_sleeve_') and i>=f['m_nStaticNodes'] and n.endswith(('_1','_2')):targets[('m_pFeModel','m_NodeIntegrator',i,'flPointDamping')]=7.;names.append(n)
assert len(targets)==8;expected=copy.deepcopy(physics)
for path,value in targets.items():expected['m_pFeModel']['m_NodeIntegrator'][path[2]]['flPointDamping']=value
raw=dict(blocks(blob)[1])[b'PHYS'];new=replace_block(blob,b'PHYS',patch(raw,targets));game.write_bytes(new);actual=read(game,'PHYS');assert actual==expected
payload=ROOT/p['payload'];shutil.copy2(game,payload/name);pack(payload,ROOT/'reports/v48_review.vpk');(ROOT/'reports/v48_physics.json').write_text(json.dumps(actual,indent=2));(ROOT/'reports/v48_sleeve_damping_patch.json').write_text(json.dumps({'passed':True,'controls':names,'point_damping_per_second':7.,'eight_scalar_values_changed':True,'native_numeric_lanes_and_binary_blob_payloads_otherwise_retained':True,'all_other_parsed_physics_fields_exact':True},indent=2));print('PATCHED native damping for eight sleeve stations; all other PHYS fields preserved')
