"""Keep stock main/control graphs; modify only ranged selection and second jump."""
import copy,json,sys
from pathlib import Path
from runtime_common import ROOT,parse_kv3,save,walk
# Reuse only node/edge constructors; do not run the old graph wiring pipeline.
exec((ROOT/'scripts/wire_runtime_graphs.py').read_text().split('inventory=')[0])
plan_path=Path(sys.argv[sys.argv.index('--plan')+1]) if '--plan' in sys.argv else ROOT/'config/runtime_v9_plan.json';plan=json.loads(plan_path.read_text());content=Path(plan['content']);namespace=plan.get('namespace','v9')
inventory=json.loads((ROOT/'reports/runtime_graph_inventory.json').read_text())
main=parse_kv3((ROOT/'assets/rem/runtime_graphs/hero.vnmgraph+familiar.vnmgraph').read_text())
seed=next(n for n in main['m_pRootGraph']['m_nodes'] if n.get('m_name')=='random_seed' and 'ControlParameter' in n.get('_class',''))
rows=[]
for original,info in inventory.items():
    if not any(s in original for s in ('/hero_shoot.vnmgraph+','/hero_jump_inair.vnmgraph+')):continue
    doc=parse_kv3((ROOT/info['file']).read_text());variation=original.split('+')[-1].removesuffix('.vnmgraph');stem=Path(original.split('+')[0]).stem+'_'+variation
    target='animgraphs/invoker_rem/'+namespace+'/'+stem+'.vnmgraph'
    controls=doc['m_pRootGraph']['m_nodes']
    existing=next((n for n in controls if n.get('m_name')=='random_seed' and 'ControlParameter' in n.get('_class','')),None)
    if 'hero_shoot' in original and not existing:existing=copy.deepcopy(seed);controls.append(existing)
    changed=0
    for g in list(walk(doc)):
        if g.get('_class')!='CNmGraphDocFlowGraph':continue
        for old in list(g['m_nodes']):
            if old.get('_class')!='CNmGraphDocClipNode':continue
            path=old['m_pDefaultVariationData'].get('m_clip','');base=Path(path).stem
            if 'hero_jump_inair' in original and base=='jump_ground' and old.get('m_name')=='jump_air':
                old['m_pDefaultVariationData']['m_clip']='models/invoker_rem/'+namespace+'/double_jump.vnmclip';old['m_bSampleRootMotion']=False;changed+=1
                if plan.get('stability_mode'):old['m_bAllowLooping']=False
            if 'hero_shoot' not in original or base!='shoot_idle':continue
            old_pins={p['m_ID']:i for i,p in enumerate(old['m_inputPins'])}
            inputs=[c for c in g['m_connections'] if c['m_toNodeID']==old['m_ID']]
            g['m_connections']=[c for c in g['m_connections'] if c not in inputs]
            ref=node('CNmGraphDocFloatParameterReferenceNode','random_seed',outputs=[('Value','Float')],m_parameterUUID=existing['m_ID'],m_parameterValueType='Float',m_parameterName='random_seed',m_parameterGroupName='')
            choices=[f'ranged_{i:02}' for i in range(1,8)]
            selector=node('CNmGraphDocParameterizedClipSelectorNode',old['m_name'],inputs=[('Parameter','Float')]+[(n,'Pose',True) for n in choices],outputs=[('Pose','Pose')],m_optionLabels=choices,m_bIgnoreInvalidOptions=False,m_pDefaultVariationData={'_class':'CNmGraphDocParameterizedClipSelectorNode::CData','m_optionWeights':[1]*7},m_overrides=[],m_defaultResourceName='')
            selector['m_ID']=old['m_ID'];selector['m_outputPins']=old['m_outputPins'];old.clear();old.update(selector);g['m_nodes'].append(ref);connect(g,ref,old)
            for i,name in enumerate(choices):
                c=clip(name,False);c['m_pDefaultVariationData']['m_clip']='models/invoker_rem/'+namespace+'/'+name+'.vnmclip';g['m_nodes'].append(c);connect(g,c,old,i+1)
                for edge in inputs:
                    e=copy.deepcopy(edge);e['m_ID']=uid();e['m_toNodeID']=c['m_ID'];e['m_inputPinID']=c['m_inputPins'][old_pins[edge['m_inputPinID']]]['m_ID'];g['m_connections'].append(e)
            changed+=1
    assert changed>0,original
    assert any(v['m_ID']==variation for v in doc['m_variationHierarchy']['m_variations'])
    save(content/target,doc)
    rows.append({'source':target,'compiled':target+'+'+variation+'.vnmgraph_c','override':original+'_c','modified_clip_nodes':changed})
assert len(rows)==3
plan['leaf_graphs']=rows;plan_path.write_text(json.dumps(plan,indent=2));print('PREPARED three leaf graphs; main/control/aim/melee graphs remain stock',flush=True)
