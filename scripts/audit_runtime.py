"""Check compiled runtime resources, not merely the authoring documents."""
import re
import subprocess
from runtime_common import ROOT, Path, json, parse_kv3, walk

ADDON=Path(r'C:\dev\tools\Reduced_CSDK_13\game\citadel_addons\invoker_rem')
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
def read(path,block='DATA'):
    text=subprocess.check_output([str(CLI),'-i',str(ADDON/path),'-b',block],encoding='utf-8',errors='replace')
    body=text.split(f'--- Data for block "{block}" ---')[1]
    return parse_kv3(re.sub(r'#\[.*?\]','[]',body,flags=re.S))

expected=json.loads((ROOT/'config/runtime_skeleton_expected.json').read_text())
skel=read('models/heroes_wip/familiar/familiar.vnmskel_c')
assert skel['m_boneIDs']==expected['bone_ids']
assert skel['m_parentIndices']==expected['parent_indices']
assert skel['m_numBonesToSampleAtLowLOD']==expected['low_lod_count']==49
channels=skel['m_floatChannelSets'][0]['m_channelIDs']
assert set(channels)==set(expected['facial_channels']) and len(channels)==50
mask=next(m for m in skel['m_maskDefinitions'] if m['m_ID']=='Invoker_Orbs')
assert sum(mask['m_primaryWeightList']['m_weights'])==18
life=json.loads((ROOT/'config/runtime_dragon_life.json').read_text())
dragon_mask=next(m for m in skel['m_maskDefinitions'] if m['m_ID']=='Dragon_Guides')
assert sum(dragon_mask['m_primaryWeightList']['m_weights'])==len(life['guides'])==16

actions=json.loads((ROOT/'reports/runtime_action_export.json').read_text())
for action in actions:
    clip=read('models/invoker_rem/clips/'+action['clip']+'.vnmclip_c')
    if (ROOT/'config/runtime_recovery.json').exists() and action['clip'].startswith('dragon_'):
        assert not clip['m_floatChannelData']
        continue
    floats=clip['m_floatChannelData'][0]
    assert floats['m_setID']=='facial' and len(floats['m_channelSettings'])==50
    if action['clip']=='idle':
        assert floats['m_channelSettings'][channels.index('eyeClosed')]['m_range']['m_flRangeLength']>.99

bindings=json.loads((ROOT/'config/runtime_bindings.json').read_text())
for key in ('gameplay_graph','ui_graph'):
    graph=read(bindings[key]+'_c')
    if bindings.get('recovery_mode'):
        assert not any(n.get('m_bone')=='balloon_attach' for n in graph['m_nodes'])
        continue
    follow=next(n for n in graph['m_nodes'] if n.get('m_bone')=='balloon_attach')
    assert follow['m_followTargetBone']=='hand_R'
    enabled=next(n for n in graph['m_nodes'] if n['m_nNodeIdx']==follow['m_nEnabledNodeIdx'])
    assert enabled['m_bValue'] is True
assert len(bindings['clip_changes'])==75
assert sum(c.get('clip')=='double_jump' for c in bindings['clip_changes'])==1
assert 'double_jump' in str(read('animgraphs/invoker_rem/11_hero_jump_inair.vnmgraph_c')['m_resources'])
assert not any('melee' in change['graph'] for change in bindings['clip_changes'])

physics=read('models/heroes_wip/familiar/familiar_wip.vmdl_c','PHYS')
original_text=(ROOT/'reports/original_physics_data.txt').read_text(encoding='utf-8-sig').split('--- Data for block "PHYS" ---')[1]
original=parse_kv3(re.sub(r'#\[.*?\]','[]',original_text,flags=re.S))
cloth=physics['m_pFeModel']
drag=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
volume=bool(drag.get('tail_volume_support'))
assert cloth and cloth['m_nNodeCount']==97+5*volume and cloth['m_nStaticNodes']==22+volume
assert len(cloth['m_TaperedCapsuleRigids'])==7
assert len([n for n in cloth['m_CtrlName'] if n.startswith('iv_cloth_')])==52
assert len(cloth['m_AnimStrayRadii'])==39
assert max(row['flMaxDist'] for row in cloth['m_AnimStrayRadii'])<=1.80001
drag=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
drag_names=drag['bones']+[p['name'] for p in drag['body_probes']]
offsets={(cloth['m_CtrlName'][r['nCtrlParent']],cloth['m_CtrlName'][r['nCtrlChild']]) for r in cloth['m_CtrlOsOffsets']}
assert offsets=={(n,n+'_side') for n in drag_names}
world_nodes={cloth['m_CtrlName'][i] for i in cloth['m_WorldCollisionNodes']}
guard_names={g['name'] for g in drag['body_guards']}|{f'iv_guard_tail_mid_{i}' for i in range(4)}
assert world_nodes=={n+s for n in drag_names[1:] for s in ('','_side')}|guard_names
assert len(guard_names)==24
if volume:
    assert {f'iv_guard_tail_volume_{i}' for i in range(5)}<=set(cloth['m_CtrlName'])
rod_names={tuple(sorted(cloth['m_CtrlName'][i] for i in r['nNode'])):r for r in cloth['m_Rods']}
for a,b,length in zip(drag['bones'],drag['bones'][1:],drag['tail_segment_lengths_m']):
    for suffix in ('','_side'):
        rod=rod_names[tuple(sorted((a+suffix,b+suffix)))]
        assert abs(rod['flMaxDist']-rod['flMinDist'])<1e-5
        assert abs(rod['flMaxDist']/39.37007874-length)<1e-5
body_names=['iv_drag_tail0','iv_drag_tail0_side']+[p['name']+s for p in drag['body_probes'] for s in ('','_side')]
for i,a in enumerate(body_names):
    for b in body_names[i+1:]:
        rod=rod_names[tuple(sorted((a,b)))]
        assert abs(rod['flMaxDist']-rod['flMinDist'])<1e-5
assert cloth['m_nRopeCount']==1
deformation=json.loads((ROOT/'reports/dragon_drag_deformation_audit.json').read_text())
assert deformation['passed'] and deformation['worst_body_distance_error']<.0001
def keyed(phys):
    return {(phys['m_boneNames'][j['m_nBody1']],phys['m_boneNames'][j['m_nBody2']]):j for j in phys['m_joints']}
old,new=keyed(original),keyed(physics)
assert old.keys()==new.keys() and len(new)==28
for pair,joint in old.items():
    rebuilt=new[pair]
    for key in ('m_SwingLimit','m_TwistLimit','m_bEnableCollision','m_flFriction'):
        assert rebuilt[key]==joint[key],(pair,key)
    assert max(abs(a-b) for a,b in zip(joint['m_Frame1'],rebuilt['m_Frame1']))<.00001
for step in ('icons','skeleton','clips','graphs','model'):
    raw=(ROOT/f'reports/runtime_{step}_compile.log').read_bytes()
    text=raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig')
    assert not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation|loses value information|difference in mesh and proxy|overlapped node bases',text,re.I)
icons=json.loads((ROOT/'config/runtime_icons.json').read_text())
assert len(icons)==6 and all((ADDON/row['compiled_source']).is_file() for row in icons)
materials=json.loads((ROOT/'staging/material_build.json').read_text())
for path in materials['materials']:
    material=read(path.replace('\\','/')+'_c')
    flags={v['m_name']:v['m_nValue'] for v in material['m_intParams']}
    assert material['m_shaderName']=='pbr.vfx'
    assert flags['F_USE_NPR_LIGHTING']==flags['F_USE_STATUS_EFFECTS_PROXY']==1
    assert any(p['m_name']=='g_tTintMaskRimLightMask' for p in material['m_textureParams'])
assert len(materials['translations'])==9
material=read('models/invoker_rem/invoker_trainer_dragon.vmat_c')
flags={v['m_name']:v['m_nValue'] for v in material['m_intParams']}
assert flags['F_DETAIL']==flags['F_ALPHA_TEST']==flags['F_RENDER_BACKFACES']==1
assert any(p['m_name']=='g_vDetailTexCoordOffset1' for p in material['m_dynamicParams'])
assert {'dragon_idle','dragon_move'}<={a['clip'] for a in actions}
raw=subprocess.check_output([str(CLI),'-i',str(ADDON/'models/heroes_wip/familiar/familiar_wip.vmdl_c'),'-b','DATA'],encoding='utf-8')
assert raw.count('CBoneConstraintDotToMorph')==16
if drag.get('skin_bones'):
    helpers=len(drag.get('twist_helpers',[]))
    assert raw.count('CPointConstraint')==5+helpers
    assert raw.count('CAimConstraint')==6
    assert raw.count('COrientConstraint')==5+2*helpers
    assert len(drag['skin_bones'])==5
    assert not set(drag['skin_bones']+[h['name'] for h in drag.get('twist_helpers',[])])&set(cloth['m_CtrlName'])
for item in life['bank']:
    assert item['name'] in raw
report={'passed':True,'ag2_bones_in_original_order':128,'low_lod_bones':49,'orb_mask_bones':18,
        'facial_channels':50,'compiled_clips':len(actions),'clip_bindings':75,'ragdoll_joints_restored':28,
        'cloth_nodes':cloth['m_nNodeCount'],'cloth_dynamic_nodes':cloth['m_nNodeCount']-cloth['m_nStaticNodes'],'garment_dynamic_nodes':39,'drag_dynamic_nodes':36+4*volume,
        'fixed_length_render_bones':len(drag.get('skin_bones',[])),'volume_support_stations':5*volume,
        'twist_skin_helpers':len(drag.get('twist_helpers',[])),
        'dragon_life_morphs':16,'dragon_guide_mask_bones':16,'dragon_body_collision_guards':20,'tail_midpoint_guards':4,
        'drag_rails_correctly_parented':True,'rigid_dragon_body_constraints':15,'cloth_body_capsules':7,'ui_overrides':6,'second_jump_only':True,
        'orb_follow_enabled_gameplay_and_ui':not bindings.get('recovery_mode',False),'game_tested':False,
        'movement_recovery_mode':bindings.get('recovery_mode',False),
        'global_facial_overlay':not bindings.get('recovery_mode',False),
        'hero_orbs_visible':json.loads((ROOT/'config/runtime_orbs.json').read_text()).get('on_hero',True),
        'helper_model_overrides':len(json.loads((ROOT/'config/runtime_helper.json').read_text())) if (ROOT/'config/runtime_helper.json').exists() else 0,
        'limits':['Facial float-channel application to morphs requires client verification.',
                  'Untouched stock melee/traversal clips can extend the neck.',
                  'Dragon collision guards reduce folding; zero clipping is not guaranteed.',
                  'Dragon/helper contact and attachment behavior require client testing.']}
(ROOT/'reports/runtime_audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
