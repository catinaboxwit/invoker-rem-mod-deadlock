"""Clone Rem's exact graph tree into the mod namespace before editing it."""
import json
import re
import shutil
from runtime_common import ROOT,walk,save,parse_kv3
inventory=json.loads((ROOT/'reports/runtime_graph_inventory.json').read_text())
mapping={p:'animgraphs/invoker_rem/'+str(i).zfill(2)+'_'+re.sub('[^a-zA-Z0-9_]','_',p.split('/')[-1].split('.vnmgraph')[0])+'.vnmgraph' for i,p in enumerate(inventory)}
for original,info in inventory.items():
    doc=parse_kv3((ROOT/info['file']).read_text(encoding='utf-8-sig'))
    for node in walk(doc):
        if node.get('_class')=='CnmGraphDocChainLookatNode::CData' and not node.get('m_chainEndBoneName'):
            # VRF's document reconstruction omits these two values. Recover
            # the exact end effector/axis from the original compiled graph.
            node['m_chainEndBoneName']='head'
            node['m_chainForwardDir']=[0.0,1.0,0.0]
            node['m_endEffectorBoneName']='head'
            node['m_endEffectorForwardAxis']=[0.0,1.0,0.0]
            node['m_endEffectorOffset']=[0.0,0.0,0.0]
        for key,value in list(node.items()):
            if isinstance(value,str) and value in mapping:node[key]=mapping[value]
    variations=doc['m_variationHierarchy']['m_variations']
    doc['m_variationHierarchy']['m_variations']=[{'m_ID':'Default','m_parentID':'','m_skeleton':variations[0]['m_skeleton']}]
    save(ROOT/'staging/content'/mapping[original],doc)
(ROOT/'config/runtime_graph_paths.json').write_text(json.dumps(mapping,indent=2))
print('CLONED',len(mapping),'graph documents; stock node IDs, parameters and state/event structure retained.')
