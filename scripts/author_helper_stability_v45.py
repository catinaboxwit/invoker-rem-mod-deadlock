"""Replace the helper's two incompatible native graph references at source."""
import copy,json,shutil,uuid
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk

p=copy.deepcopy(json.loads((ROOT/'config/runtime_v44_plan.json').read_text()));sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.45-helper-graph-stability',base='staging/v44_compiled',payload='staging/v45_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_stability45'),game=str(sdk/'game/citadel_addons/invoker_rem_stability45'),hero_authoring_source='config/runtime_v44_plan.json',seeds=[p['helper_graph']],compile_sources=[p['helper_graph']],native_patches=[])
old=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());source=Path(old['content'])/p['helper_graph'];doc=parse_kv3(source.read_text());nodes=list(walk(doc));template=next(n for n in nodes if n.get('_class')=='CNmGraphDocClipNode');count=0;changes=[]
for node in nodes:
    if node.get('_class')!='CNmGraphDocReferencedGraphNode':continue
    resource=node['m_pDefaultVariationData']['m_variation'];assert resource.endswith(('hero_ropeclimb.vnmgraph+familiar_helper.vnmgraph','hero_mantle.vnmgraph+familiar_helper.vnmgraph'))
    for pin in node['m_inputPins']:assert source.read_text().count(pin['m_ID'])==1,'Connected fallback input needs explicit remapping'
    replacement=copy.deepcopy(template)
    for key in ('m_ID','m_name','m_position','m_floatingComment','m_outputPins'):replacement[key]=copy.deepcopy(node[key])
    for i,pin in enumerate(replacement['m_inputPins']):pin['m_ID']=str(uuid.uuid5(uuid.NAMESPACE_URL,node['m_ID']+'/helper45/'+str(i)))
    replacement['m_pDefaultVariationData']['m_clip']=p['helper_idle'];replacement['m_bAllowLooping']=True;replacement['m_bSampleRootMotion']=False;changes.append({'source_reference_removed':resource,'node_id':node['m_ID'],'replacement_clip':p['helper_idle'],'looping':True});node.clear();node.update(replacement);count+=1
assert count==2 and not any(n.get('_class')=='CNmGraphDocReferencedGraphNode' for n in walk(doc))
content=Path(p['content']);path=content/p['helper_graph'];path.parent.mkdir(parents=True,exist_ok=True);path.write_text(source.read_text().splitlines()[0]+'\n'+serialize(doc)+'\n');shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True)
(ROOT/'config/runtime_v45_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/v45_helper_source_changes.json').write_text(json.dumps(changes,indent=2));print('AUTHORED',count,'private dragon idle fallbacks; existing idle/run locomotion untouched')
