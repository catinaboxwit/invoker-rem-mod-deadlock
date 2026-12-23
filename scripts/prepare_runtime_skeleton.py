"""Retain the exact stock AG2 bone order while adding facial channel names."""
import importlib.util
import json
from runtime_common import ROOT,parse_kv3,save
spec=importlib.util.spec_from_file_location('dmxdata',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py')
dm=importlib.util.module_from_spec(spec)
spec.loader.exec_module(dm)
text=(ROOT/'reports/runtime_skeleton_data.txt').read_text()
original=parse_kv3(text.split('--- Data for block')[1].split('---',1)[1])
order={n:i for i,n in enumerate(original['m_boneIDs'])}
high=set(original['m_boneIDs'][original['m_numBonesToSampleAtLowLOD']:])
data=dm.load(str(ROOT/'assets/rem/familiar.dmx'))
model=next(e for e in data.elements if e.type=='DmeModel')
assert set(e.name for e in model['jointList'])==set(order)
model['jointList'].sort(key=lambda e:order.get(e.name,-1))
def high_rank(node):
    ranks=([order[node.name]] if node.name in high else [])+[high_rank(c) for c in node.get('children',[]) if c.type=='DmeJoint']
    return min(ranks,default=99999)
for node in data.elements:
    if 'children' not in node:continue
    children=list(node['children'])
    low=sorted([c for c in children if c.name in order and c.name not in high],key=lambda c:order[c.name])
    priorities={c.name:high_rank(c) for c in children}
    for i,c in enumerate(low):
        if priorities[c.name]==99999:priorities[c.name]=next((high_rank(n) for n in low[i+1:] if high_rank(n)!=99999),99999)
    node['children'].sort(key=lambda e:(priorities[e.name],order.get(e.name,99999)))
target=ROOT/'staging/content/models/heroes_wip/familiar'
target.mkdir(parents=True,exist_ok=True)
data.write(str(target/'familiar.dmx'),'binary',9)
document=parse_kv3((ROOT/'assets/rem/skeleton_native.vnmskel').read_text())
morph=json.loads((ROOT/'assets/invoker_persona/expressions/morph_metadata.json').read_text())
names=[e['m_name'] for e in morph['m_morphDatas'] if e['m_name']]
names=['neutral_open' if n=='neutral_closed' else n for n in names]
document['m_floatChannelSets']=[{'m_ID':'facial','m_channelIDs':names}]
if (ROOT/'config/runtime_orbs.json').exists():
    orbs=json.loads((ROOT/'config/runtime_orbs.json').read_text())
    selected={n for mapping in orbs['mapping'].values() for n in mapping.values()}
    document['m_boneMaskSetDefinitions'].append({'m_ID':'Invoker_Orbs',
        'm_primaryWeightList':{'m_skeletonName':'models/heroes_wip/familiar/familiar.vnmskel','m_boneIDs':original['m_boneIDs'],'m_weights':[1. if n in selected else 0. for n in original['m_boneIDs']]},
        'm_secondaryWeightLists':[]})
if (ROOT/'config/runtime_dragon_life.json').exists():
    guides=set(json.loads((ROOT/'config/runtime_dragon_life.json').read_text())['guides'])
    document['m_boneMaskSetDefinitions'].append({'m_ID':'Dragon_Guides',
        'm_primaryWeightList':{'m_skeletonName':'models/heroes_wip/familiar/familiar.vnmskel','m_boneIDs':original['m_boneIDs'],
                              'm_weights':[1. if n in guides else 0. for n in original['m_boneIDs']]},'m_secondaryWeightLists':[]})
claw={n for n in original['m_boneIDs'] if n=='hand_R' or (n.startswith('finger_') and n.endswith('_R'))}
document['m_boneMaskSetDefinitions'].append({'m_ID':'Right_Claw',
    'm_primaryWeightList':{'m_skeletonName':'models/heroes_wip/familiar/familiar.vnmskel','m_boneIDs':original['m_boneIDs'],
                          'm_weights':[1. if n in claw else 0. for n in original['m_boneIDs']]},'m_secondaryWeightLists':[]})
save(target/'familiar.vnmskel',document)
(ROOT/'config/runtime_skeleton_expected.json').write_text(json.dumps({'bone_ids':original['m_boneIDs'],
    'parent_indices':original['m_parentIndices'],'low_lod_count':original['m_numBonesToSampleAtLowLOD'],
    'facial_channels':sorted(names)},indent=2))
print('PREPARED stock-compatible',len(order),'AG2 bones and',len(names),'facial channels')
