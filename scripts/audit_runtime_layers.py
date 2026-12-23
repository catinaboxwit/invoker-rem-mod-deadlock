"""Regression: prop/face idle layers must never cover locomotion bones."""
import json,subprocess,re
from pathlib import Path
from runtime_common import ROOT,parse_kv3
ADDON=Path(r'C:\dev\tools\Reduced_CSDK_13\game\citadel_addons\invoker_rem')
def read(path):
    raw=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(ADDON/path),'-b','DATA'],encoding='utf-8')
    return parse_kv3(raw.split('--- Data for block "DATA" ---')[1])
bindings=json.loads((ROOT/'config/runtime_bindings.json').read_text());results=[]
if bindings.get('recovery_mode'):
    for key in ('gameplay_graph','ui_graph'):
        graph=read(bindings[key]+'_c');nodes={n['m_nNodeIdx']:n for n in graph['m_nodes']}
        custom=[]
        for n in nodes.values():
            if n['_class']!='CNmLayerBlendNode::CDefinition':continue
            layers=n['m_layerDefinition']
            masks=[]
            for l in layers:
                sm=nodes[l['m_nInputNodeIdx']]
                if sm['_class']!='CNmStateMachineNode::CDefinition':break
                states=[nodes[s['m_nStateNodeIdx']] for s in sm['m_stateDefinitions']]
                selected={nodes.get(s['m_nLayerBoneMaskNodeIdx'],{}).get('m_boneMaskID') for s in states}
                masks.append(next(iter(selected)) if len(selected)==1 else None)
            if masks==['Dragon_Guides','Right_Claw']:
                assert all(l['m_bIsStateMachineLayer'] for l in layers)
                assert n['m_bOnlySampleBaseRootMotion']
                custom.append(n)
        assert len(custom)==1,(key,len(custom))
        for n in nodes.values():
            if n['_class']=='CNmClipNode::CDefinition':
                resource=graph['m_resources'][n['m_nDataSlotIdx']]
                assert not any(resource.endswith('/'+s+'.vnmclip') for s in ('orbs','face_ranged','face_cast','face_damage','damage_heavy'))
                if key=='gameplay_graph':assert not resource.endswith('/idle.vnmclip')
        results.append({'graph':key,'state_masks':['Dragon_Guides','Right_Claw'],'global_idle_face_orb_layers':False})
    skel=read('models/heroes_wip/familiar/familiar.vnmskel_c')
    for mask_id in ('Dragon_Guides','Right_Claw'):
        mask=next(m for m in skel['m_maskDefinitions'] if m['m_ID']==mask_id)['m_primaryWeightList']
        selected=[n for n,w in zip(mask['m_boneIDs'],mask['m_weights']) if w]
        assert not any(n.startswith(('arm_','leg_','ankle','pelvis','spine')) for n in selected)
    report={'passed':True,'recovery_mode':True,'graphs':results,'game_tested':False}
    (ROOT/'reports/v7_layer_mask_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    raise SystemExit(0)
for key in ('gameplay_graph','ui_graph'):
    graph=read(bindings[key]+'_c');nodes={n['m_nNodeIdx']:n for n in graph['m_nodes']}
    checked=[]
    for n in nodes.values():
        if n['_class']!='CNmStateNode::CDefinition' or n['m_nLayerBoneMaskNodeIdx']<0:continue
        child=nodes[n['m_nChildNodeIdx']]
        if child['_class']!='CNmClipNode::CDefinition':continue
        resource=graph['m_resources'][child['m_nDataSlotIdx']]
        if not resource.startswith('models/invoker_rem/clips/'):continue
        mask=nodes[n['m_nLayerBoneMaskNodeIdx']];clip=Path(resource).stem
        if clip=='orbs':assert mask.get('m_boneMaskID')=='Invoker_Orbs'
        elif clip.startswith('dragon_'):assert mask.get('m_boneMaskID')=='Dragon_Guides'
        elif mask.get('m_boneMaskID')=='Right_Claw':assert clip=='idle'
        else:assert mask.get('m_flBoneWeight')==0.,(clip,mask)
        checked.append({'clip':clip,'mask':mask.get('m_boneMaskID','all bones zero')})
    assert len(checked)==(9 if key=='gameplay_graph' else 3),(key,checked)
    results.append({'graph':key,'masked_states':checked})
skel=read('models/heroes_wip/familiar/familiar.vnmskel_c')
claw=next(m for m in skel['m_maskDefinitions'] if m['m_ID']=='Right_Claw')
selected=[n for n,w in zip(skel['m_boneIDs'],claw['m_primaryWeightList']['m_weights']) if w]
assert selected and all(n=='hand_R' or n.startswith('finger_') and n.endswith('_R') for n in selected)
assert not any(n.startswith(('arm_','leg_','ankle','pelvis','spine')) for n in selected)
report={'passed':True,'unmasked_idle_overlay_regression_fixed':True,'claw_bones':selected,'graphs':results,'game_tested':False}
(ROOT/'reports/v6_layer_mask_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
