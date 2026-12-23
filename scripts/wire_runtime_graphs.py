"""Wire custom clips, orb layers and contextual facial states into cloned graphs."""
import copy
import json
import uuid
from runtime_common import ROOT,walk,parse_kv3,save
serial=0
def uid():
    global serial
    serial+=1
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'invoker-rem-runtime-'+str(serial)))
def pin(name,kind,dynamic=False):return {'m_ID':uid(),'m_name':name,'m_type':kind,'m_bIsDynamicPin':dynamic,'m_bAllowMultipleOutConnections':False}
def node(cls,name='',inputs=(),outputs=(),**extra):
    value={'_class':cls,'m_ID':uid(),'m_name':name,'m_floatingComment':'','m_position':[0.0,0.0],
           'm_inputPins':[pin(*p) for p in inputs],'m_outputPins':[pin(*p) for p in outputs]}
    value.update(extra)
    return value
def graph(kind='BlendTree'):return {'_class':'CNmGraphDocStateMachineGraph' if kind=='StateMachine' else 'CNmGraphDocFlowGraph','m_ID':uid(),'m_nodes':[],'m_graphType':kind,'m_viewOffset':[0.,0.],'m_flViewZoom':1.,'m_connections':[]}
def connect(g,a,b,port=0,out=0):
    g['m_connections'].append({'m_ID':uid(),'m_fromNodeID':a['m_ID'],'m_outputPinID':a['m_outputPins'][out]['m_ID'],
                               'm_toNodeID':b['m_ID'],'m_inputPinID':b['m_inputPins'][port]['m_ID']})
def clip(name,loop=True):
    return node('CNmGraphDocClipNode',name,[('Play In Reverse','Bool'),('Reset Time','Bool')],[('Pose','Pose')],
        m_pDefaultVariationData={'_class':'CNmGraphDocClipNode::CData','m_clip':f'models/invoker_rem/clips/{name}.vnmclip','m_flSpeedMultiplier':1.,'m_nStartSyncEventOffset':0},
        m_overrides=[],m_defaultResourceName='',m_bSampleRootMotion=False,m_bAllowLooping=loop,m_graphEvents=[])
def result():return node('CNmGraphDocPoseResultNode',inputs=[('Out','Pose')],m_resultType='Pose')
inventory=json.loads((ROOT/'reports/runtime_graph_inventory.json').read_text())
paths=json.loads((ROOT/'config/runtime_graph_paths.json').read_text())
source=parse_kv3((ROOT/inventory[next(iter(inventory))]['file']).read_text())
controls={n['m_name']:n for n in source['m_pRootGraph']['m_nodes'] if 'ControlParameterNode' in n.get('_class','')}
def ensure_control(doc,name):
    root=doc['m_pRootGraph']
    existing=next((n for n in root['m_nodes'] if n.get('m_name')==name and 'ControlParameterNode' in n.get('_class','')),None)
    if existing:return existing
    value=copy.deepcopy(controls[name]);root['m_nodes'].append(value);return value
def reference(doc,name):
    control=ensure_control(doc,name)
    kind=control['_class'].split('GraphDoc')[1].split('Control')[0]
    return node('CNmGraphDoc'+kind+'ParameterReferenceNode',name,outputs=[('Value',kind)],
                m_parameterUUID=control['m_ID'],m_parameterValueType=kind,m_parameterName=name,m_parameterGroupName='')
changes=[]
for original,path in paths.items():
    file=ROOT/'staging/content'/path
    doc=parse_kv3(file.read_text())
    for g in list(walk(doc)):
        if g.get('_class')!='CNmGraphDocFlowGraph':continue
        for existing in list(g['m_nodes']):
            if existing.get('_class')!='CNmGraphDocClipNode':continue
            old=existing['m_pDefaultVariationData'].get('m_clip','')
            base=old.rsplit('/',1)[-1].split('.vnmclip')[0]
            family=None
            if ('_run_' in base or base.endswith('_run')) and 'loco' in original and '_crouch_' not in base and not base.endswith('_center'):family=[f'run_{i:02}' for i in range(1,7)]
            if base=='shoot_idle':family=[f'ranged_{i:02}' for i in range(1,8)]
            if family:
                old_pins={p['m_ID']:i for i,p in enumerate(existing['m_inputPins'])}
                old_inputs=[c for c in g['m_connections'] if c['m_toNodeID']==existing['m_ID']]
                g['m_connections']=[c for c in g['m_connections'] if c not in old_inputs]
                random=reference(doc,'random_seed')
                g['m_nodes'].append(random)
                output=existing['m_outputPins']
                selector=node('CNmGraphDocParameterizedClipSelectorNode',existing['m_name'],
                    inputs=[('Parameter','Float')]+[(n,'Pose',True) for n in family],outputs=[('Pose','Pose')],
                    m_optionLabels=family,m_bIgnoreInvalidOptions=False,
                    m_pDefaultVariationData={'_class':'CNmGraphDocParameterizedClipSelectorNode::CData','m_optionWeights':[1]*len(family)},
                    m_overrides=[],m_defaultResourceName='')
                selector['m_ID']=existing['m_ID'];selector['m_outputPins']=output
                existing.clear();existing.update(selector)
                connect(g,random,existing)
                for i,name in enumerate(family):
                    value=clip(name,loop=family[0].startswith('run'))
                    g['m_nodes'].append(value);connect(g,value,existing,i+1)
                    # Retain per-shot reset and reverse signals when a clip
                    # becomes a selector, so repeated fire retriggers motion.
                    for old_input in old_inputs:
                        new_connection=copy.deepcopy(old_input)
                        new_connection['m_ID']=uid()
                        new_connection['m_toNodeID']=value['m_ID']
                        new_connection['m_inputPinID']=value['m_inputPins'][old_pins[old_input['m_inputPinID']]]['m_ID']
                        g['m_connections'].append(new_connection)
                changes.append({'graph':path,'old':old,'variants':family})
            else:
                replacement=None
                if base.endswith('_run_center') and '_crouch_' not in base:replacement='idle'
                if base in ('weapon_stand_idle','weapon_stand_idle_long','out_of_combat_stand_idle','weapon_to_occ_idle','ability_stand_idle','item_stand_idle','ui_hero_select','ui_hero_reveal','ui_shop','ui_postgame'):replacement='idle'
                if base=='ability_stand_cast':replacement='cast_stand'
                if base=='ability_hit_the_sack_toss':replacement='cast_sack'
                if base=='knockdown_small':replacement='damage_heavy'
                # Only the air-jump state: ground, wall and dash jumps stay stock.
                if base=='jump_ground' and existing.get('m_name')=='jump_air' and 'hero_jump_inair' in original:replacement='double_jump'
                if replacement:
                    existing['m_pDefaultVariationData']['m_clip']=f'models/invoker_rem/clips/{replacement}.vnmclip'
                    existing['m_bSampleRootMotion']=False
                    changes.append({'graph':path,'old':old,'clip':replacement})
    save(file,doc)

# A separate state machine supplies facial channels using real game controls.
# Bone mask zero prevents facial states from changing the body's pose.
main_path=next(v for k,v in paths.items() if k.endswith('/hero.vnmgraph+familiar.vnmgraph'))
ui_path=next(v for k,v in paths.items() if k.endswith('/hero_ui.vnmgraph+familiar.vnmgraph'))
main=parse_kv3((ROOT/'staging/content'/main_path).read_text())
def mask_node(name):
    return node('CNmGraphDocBoneMaskNode',name,outputs=[('Bone Mask','BoneMask')],m_pDefaultVariationData={'_class':'CNmGraphDocBoneMaskNode::CData','m_overrideMaskID':''},m_overrides=[],m_defaultResourceName='',m_maskID=name)
def state(name,clip_name,mask):
    g=graph()
    layer_graph=graph();layer_graph['m_graphType']='ValueTree'
    sample=clip(clip_name)
    out=result()
    layer=node('CNmGraphDocStateLayerDataNode',inputs=[('Layer Weight','Float'),('Root Motion Weight','Float'),('Layer Mask','BoneMask')],m_resultType='Special')
    mask_value=mask_node(mask) if mask else node('CNmGraphDocFixedWeightBoneMaskNode',outputs=[('Bone Mask','BoneMask')],m_flBoneWeight=0.)
    g['m_nodes']=[sample,out]
    layer_graph['m_nodes']=[layer,mask_value]
    connect(g,sample,out);connect(layer_graph,mask_value,layer,2)
    return {'_class':'CNmGraphDocStateNode','m_ID':uid(),'m_name':name,'m_floatingComment':'','m_position':[0.,0.],
            'm_type':'BlendTreeState','m_cloneSourceStateID':'00000000-0000-0000-0000-000000000000',
            'm_stateEvents':[],'m_timedStateEvents':[],'m_events':[],'m_entryEvents':[],'m_executeEvents':[],'m_exitEvents':[],
            'm_timeRemainingEvents':[],'m_timeElapsedEvents':[],'m_bUseActualElapsedTimeInStateForTimedEvents':False,'m_pChildGraph':g,'m_pSecondaryGraph':layer_graph}
def machine(name,states):
    g=graph('StateMachine');g['m_nodes']=list(states);g['m_entryStateID']=states[0]['m_ID']
    g.pop('m_connections',None)
    entry=graph('EntryOverrideTree')
    conditions=node('CNmGraphDocEntryStateOverrideConditionsNode',inputs=[(s['m_name'],'Bool',True) for s in states],m_resultType='Special',m_pinToStateMapping=[s['m_ID'] for s in states])
    entry['m_nodes']=[conditions]
    global_graph=graph('GlobalTransitionConduit')
    for s in states:
        global_graph['m_nodes'].append(node('CNmGraphDocGlobalTransitionNode',s['m_name'],inputs=[('Condition','Bool'),('Duration Override','Float'),('Sync Event Override','Float'),('Start Bone Mask','BoneMask'),('Target Sync ID','ID')],
            m_resultType='Special',m_flDurationSeconds=.16,m_bClampDurationToSource=False,m_rootMotionBlend='Blend',m_blendWeightEasing='Linear',
            m_flBoneMaskBlendInTimePercentage=.33,m_timeMatchMode='None',m_flTimeOffset=0.,m_bCanBeForced=False,m_stateID=s['m_ID']))
    for cls,sub in [('CNmGraphDocEntryStateOverrideConduitNode',entry),('CNmGraphDocGlobalTransitionConduitNode',global_graph)]:
        g['m_nodes'].append({'_class':cls,'m_ID':uid(),'m_name':'','m_floatingComment':'','m_position':[0.,0.],'m_pSecondaryGraph':sub})
    return node('CNmGraphDocStateMachineNode',name,outputs=[('Pose','Pose')],m_pChildGraph=g)
def context_condition(g,target):
    # One priority expression per destination avoids mutually true transitions.
    flinch=reference(main,'flinch');action=reference(main,'hero_action');shoot_id=reference(main,'shoot');base_action=reference(main,'base_action')
    g['m_nodes'] += [flinch,action,shoot_id,base_action]
    heavy=node('CNmGraphDocIDComparisonNode',inputs=[('ID','ID')],outputs=[('Result','Bool')],m_comparison='Matches',m_values=['knockdown_large_start','knockdown_large_loop','knockdown_large_getup','knockdown_medium_start','knockdown_medium_loop','knockdown_small_start','knockdown_small_loop'])
    damage=node('CNmGraphDocIDComparisonNode',inputs=[('ID','ID')],outputs=[('Result','Bool')],m_comparison='DoesntMatch',m_values=['','none','None'])
    shoot=node('CNmGraphDocIDComparisonNode',inputs=[('ID','ID')],outputs=[('Result','Bool')],m_comparison='DoesntMatch',m_values=['','none','None'])
    casting=node('CNmGraphDocIDComparisonNode',inputs=[('ID','ID')],outputs=[('Result','Bool')],m_comparison='Matches',m_values=['casting','naptime_casting','sack_casting','attach_casting','instant_cast'])
    g['m_nodes'] += [damage,casting,shoot,heavy]
    connect(g,flinch,damage);connect(g,action,casting);connect(g,shoot_id,shoot);connect(g,base_action,heavy)
    def invert(a):
        value=node('CNmGraphDocNotNode',inputs=[('Value','Bool')],outputs=[('Result','Bool')]);g['m_nodes'].append(value);connect(g,a,value);return value
    def all_of(values):
        if len(values)==1:return values[0]
        value=node('CNmGraphDocAndNode',inputs=[('Input '+str(i),'Bool',True) for i in range(len(values))],outputs=[('Result','Bool')]);g['m_nodes'].append(value)
        for i,v in enumerate(values):connect(g,v,value,i)
        return value
    if target=='Heavy Damage':return heavy
    if target=='Damage':return all_of([invert(heavy),damage])
    if target=='Cast':return all_of([invert(heavy),invert(damage),casting])
    if target=='Ranged':return all_of([invert(heavy),invert(damage),invert(casting),shoot])
    return all_of([invert(heavy),invert(damage),invert(casting),invert(shoot)])
face_states=[state('Idle','idle',None),state('Ranged','face_ranged',None),state('Cast','face_cast',None),state('Damage','face_damage',None),state('Heavy Damage','damage_heavy',None)]
facial=machine('Invoker facial event states',face_states)
for start in face_states:
    for end in face_states:
        if start==end:continue
        g=graph('TransitionConduit')
        condition=context_condition(g,end['m_name'])
        if start['m_name'] in ('Damage','Heavy Damage'):
            hold=node('CNmGraphDocTimeConditionNode',inputs=[('Time Value (optional)','Float')],outputs=[('Result','Bool')],m_flComparand=.25,m_type='ElapsedTime',m_operator='GreaterThan')
            both=node('CNmGraphDocAndNode',inputs=[('And','Bool'),('And','Bool')],outputs=[('Result','Bool')])
            g['m_nodes'] += [hold,both];connect(g,condition,both);connect(g,hold,both,1);condition=both
        transition=node('CNmGraphDocTransitionNode','Face recovery',inputs=[('Condition','Bool'),('Duration Override','Float'),('Sync Event Override','Float'),('Start Bone Mask','BoneMask'),('Target Sync ID','ID')],
            m_resultType='Special',m_flDurationSeconds=.06 if end['m_name']=='Damage' else .16,m_bClampDurationToSource=False,
            m_rootMotionBlend='Blend',m_blendWeightEasing='Linear',m_flBoneMaskBlendInTimePercentage=.33,m_timeMatchMode='None',m_flTimeOffset=0.,m_bCanBeForced=True)
        g['m_nodes'].append(transition);connect(g,condition,transition)
        facial['m_pChildGraph']['m_nodes'].append({'_class':'CNmGraphDocTransitionConduitNode','m_ID':uid(),'m_name':'Face context','m_floatingComment':'','m_position':[0.,0.],
            'm_startStateID':start['m_ID'],'m_endStateID':end['m_ID'],'m_pSecondaryGraph':g})
orb=machine('Invoker orb base animations',[state('Orbs','orbs','Invoker_Orbs')])
def dragon_machine(doc,moving=True):
    states=[state('Dragon idle','dragon_idle','Dragon_Guides')]
    if moving:states.append(state('Dragon moving','dragon_move','Dragon_Guides'))
    value=machine('Dragon living motion',states)
    if moving:
        for a,b in [(states[0],states[1]),(states[1],states[0])]:
            g=graph('TransitionConduit');speed=reference(doc,'move_speed')
            condition=node('CNmGraphDocFloatComparisonNode',inputs=[('Float','Float'),('Comparand (Optional)','Float')],outputs=[('Result','Bool')],
                m_comparison='GreaterThan' if b==states[1] else 'LessThanEqual',m_flComparisonValue=.1,m_flEpsilon=0.)
            transition=node('CNmGraphDocTransitionNode','Dragon motion blend',inputs=[('Condition','Bool'),('Duration Override','Float'),('Sync Event Override','Float'),('Start Bone Mask','BoneMask'),('Target Sync ID','ID')],
                m_resultType='Special',m_flDurationSeconds=.25,m_bClampDurationToSource=False,m_rootMotionBlend='Blend',
                m_blendWeightEasing='Linear',m_flBoneMaskBlendInTimePercentage=.33,m_timeMatchMode='None',m_flTimeOffset=0.,m_bCanBeForced=False)
            g['m_nodes']=[speed,condition,transition];connect(g,speed,condition);connect(g,condition,transition)
            value['m_pChildGraph']['m_nodes'].append({'_class':'CNmGraphDocTransitionConduitNode','m_ID':uid(),'m_name':'Hero movement','m_floatingComment':'','m_position':[0.,0.],
                'm_startStateID':a['m_ID'],'m_endStateID':b['m_ID'],'m_pSecondaryGraph':g})
    return value
dragon=dragon_machine(main) if (ROOT/'config/runtime_dragon_life.json').exists() else None
if (ROOT/'config/runtime_recovery.json').exists():
    # Recovery: the hero's pose comes exclusively from the gameplay tree.
    # Keep only bounded prop/finger states with their explicit bone masks.
    # No global full-body idle/face layer.
    def bounded_layers(doc, is_ui=False):
        g=doc['m_pRootGraph'];out_node=next(n for n in g['m_nodes'] if n['_class']=='CNmGraphDocPoseResultNode')
        edge=next(c for c in g['m_connections'] if c['m_toNodeID']==out_node['m_ID'])
        living=dragon_machine(doc,not is_ui) if dragon else None
        items=([(living,'Dragon_Guides')] if living else [])+[(machine('Bounded claw',[state('Claw','claw','Right_Claw')]),'Right_Claw')]
        blend=node('CNmGraphDocLayerBlendNode','Bounded dragon and claw',inputs=[('Base Node','Pose')]+[('Layer '+str(i),'Special') for i in range(len(items))],outputs=[('Pose','Pose')],m_onlySampleBaseRootMotion=True)
        edge['m_toNodeID']=blend['m_ID'];edge['m_inputPinID']=blend['m_inputPins'][0]['m_ID']
        g['m_nodes'].append(blend)
        for i,(pose,mask_id) in enumerate(items):
            wrapper=node('CNmGraphDocStateMachineLayerNode','Bounded '+mask_id,inputs=[('State Machine','Pose')],outputs=[('Layer','Special')],m_isSynchronized=False,m_ignoreEvents=True,m_blendMode='Overlay')
            g['m_nodes'] += [pose,wrapper]
            connect(g,pose,wrapper);connect(g,wrapper,blend,i+1)
        connect(g,blend,out_node)
    bounded_layers(main)
    save(ROOT/'staging/content'/main_path,main)
    ui=parse_kv3((ROOT/'staging/content'/ui_path).read_text());bounded_layers(ui,True);save(ROOT/'staging/content'/ui_path,ui)
    report={'gameplay_graph':main_path,'ui_graph':ui_path,'clip_changes':changes,'recovery_mode':True,
            'global_facial_overlay':False,'hero_orb_layer':False,'orb_follow':None,
            'melee_graph_modified':False,'facial_behavior':'Per-action float channels retained; contextual global facial state machine suspended during movement diagnosis.',
            'bounded_layer_masks':['Dragon_Guides','Right_Claw'],'game_tested':False}
    (ROOT/'config/runtime_bindings.json').write_text(json.dumps(report,indent=2))
    print('WIRED recovery gameplay tree with',len(changes),'clip bindings; bounded dragon/claw states; no global idle overlay')
    import sys
    sys.exit(0)
root=main['m_pRootGraph']
out=next(n for n in root['m_nodes'] if n.get('_class')=='CNmGraphDocPoseResultNode')
incoming=next(c for c in root['m_connections'] if c['m_toNodeID']==out['m_ID'])
claw=machine('Invoker permanent claw',[state('Claw','idle','Right_Claw')])
layers=[orb]+([dragon] if dragon else [])+[claw,facial]
layer=node('CNmGraphDocLayerBlendNode','Invoker runtime props and face',inputs=[('Base Node','Pose')]+[('Layer '+str(i),'Special') for i in range(len(layers))],outputs=[('Pose','Pose')],m_onlySampleBaseRootMotion=True)
incoming['m_toNodeID']=layer['m_ID'];incoming['m_inputPinID']=layer['m_inputPins'][0]['m_ID']
root['m_nodes'] += layers+[layer]
for i,m in enumerate(layers):
    wrapper=node('CNmGraphDocStateMachineLayerNode','Invoker layer '+str(i),inputs=[('State Machine','Pose')],outputs=[('Layer','Special')],m_isSynchronized=False,m_ignoreEvents=True,m_blendMode='Overlay')
    root['m_nodes'].append(wrapper);connect(root,m,wrapper);connect(root,wrapper,layer,i+1)
follow=node('CnmGraphDocFollowBoneNode','Orb anchor follows claw',inputs=[('Input','Pose'),('Enabled','Bool')],outputs=[('Result','Pose')],
    m_pDefaultVariationData={'_class':'CnmGraphDocFollowBoneNode::CData','m_boneName':'balloon_attach','m_followTargetBoneName':'hand_R'},m_overrides=[],m_defaultResourceName='',m_mode='RotationAndTranslation')
root['m_nodes'].append(follow);connect(root,layer,follow);connect(root,follow,out)
enabled=node('CnmGraphDocConstBoolNode','Orb attachment enabled',outputs=[('Value','Bool')],m_bValue=True)
root['m_nodes'].append(enabled);connect(root,enabled,follow,1)
save(ROOT/'staging/content'/main_path,main)
ui=parse_kv3((ROOT/'staging/content'/ui_path).read_text())
g=ui['m_pRootGraph']
out_ui=next(n for n in g['m_nodes'] if n.get('_class')=='CNmGraphDocPoseResultNode')
incoming_ui=next(c for c in g['m_connections'] if c['m_toNodeID']==out_ui['m_ID'])
ui_orbs=machine('Invoker UI orbs',[state('Orbs','orbs','Invoker_Orbs')])
ui_dragon=dragon_machine(ui,False) if dragon else None
ui_layer=node('CNmGraphDocLayerBlendNode','UI orb layer',inputs=[('Base Node','Pose'),('Layer 0','Special')]+([('Layer 1','Special')] if ui_dragon else [])+[('Claw','Special')],outputs=[('Pose','Pose')],m_onlySampleBaseRootMotion=True)
incoming_ui['m_toNodeID']=ui_layer['m_ID'];incoming_ui['m_inputPinID']=ui_layer['m_inputPins'][0]['m_ID']
ui_wrapper=node('CNmGraphDocStateMachineLayerNode','UI props',inputs=[('State Machine','Pose')],outputs=[('Layer','Special')],m_isSynchronized=False,m_ignoreEvents=True,m_blendMode='Overlay')
ui_follow=node('CnmGraphDocFollowBoneNode','UI claw anchor',inputs=[('Input','Pose'),('Enabled','Bool')],outputs=[('Result','Pose')],
    m_pDefaultVariationData={'_class':'CnmGraphDocFollowBoneNode::CData','m_boneName':'balloon_attach','m_followTargetBoneName':'hand_R'},m_overrides=[],m_defaultResourceName='',m_mode='RotationAndTranslation')
ui_enabled=node('CnmGraphDocConstBoolNode',outputs=[('Value','Bool')],m_bValue=True)
g['m_nodes'] += [ui_orbs,ui_layer,ui_wrapper,ui_follow,ui_enabled]
connect(g,ui_orbs,ui_wrapper);connect(g,ui_wrapper,ui_layer,1);connect(g,ui_layer,ui_follow);connect(g,ui_enabled,ui_follow,1);connect(g,ui_follow,out_ui)
if ui_dragon:
    wrapper=node('CNmGraphDocStateMachineLayerNode','UI dragon motion',inputs=[('State Machine','Pose')],outputs=[('Layer','Special')],m_isSynchronized=False,m_ignoreEvents=True,m_blendMode='Overlay')
    g['m_nodes'] += [ui_dragon,wrapper];connect(g,ui_dragon,wrapper);connect(g,wrapper,ui_layer,2)
ui_claw=machine('UI permanent claw',[state('Claw','idle','Right_Claw')])
wrapper=node('CNmGraphDocStateMachineLayerNode','UI claw',inputs=[('State Machine','Pose')],outputs=[('Layer','Special')],m_isSynchronized=False,m_ignoreEvents=True,m_blendMode='Overlay')
g['m_nodes'] += [ui_claw,wrapper];connect(g,ui_claw,wrapper);connect(g,wrapper,ui_layer,3 if ui_dragon else 2)
save(ROOT/'staging/content'/ui_path,ui)
report={'gameplay_graph':main_path,'ui_graph':ui_path,'clip_changes':changes,
        'facial_priority':['Heavy Damage','Damage','Cast','Ranged','Idle'],'face_bone_mask':0,'orb_follow':'balloon_attach -> hand_R',
        'melee_graph_modified':False,'dragon_motion':'Native idle/run morph banks via 16 masked, unweighted guide bones; move_speed > 0.1; 0.25 second blend.' if dragon else None,'game_tested':False}
(ROOT/'config/runtime_bindings.json').write_text(json.dumps(report,indent=2))
print('WIRED',len(changes),'clip bindings, six run/seven ranged choices, facial states and orb follow/layer')
