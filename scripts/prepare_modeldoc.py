"""Prepare an uncompiled ModelDoc candidate preserving current Rem metadata."""
import json
import shutil
import sys
import math
import re
from pathlib import Path
from facial_data import parse_kv3

ROOT=Path(__file__).resolve().parents[1]
original=ROOT/'assets/rem/modeldoc/familiar_wip.vmdl'
data=parse_kv3(original.read_text(encoding='utf-8-sig'))
nodes=data['rootNode']['children']
if (ROOT/'config/runtime_recovery.json').exists():
    current=parse_kv3((ROOT/'assets/rem/patch_20261105/modeldoc/familiar_wip.vmdl').read_text(encoding='utf-8-sig'))
    current_nodes=current['rootNode']['children']
    # These lists describe the current game's attachment/camera/sound interface,
    # independently of the authored geometry, skeleton and animation bindings.
    for kind in ('AttachmentList','GameDataList'):
        replacement=next(n for n in current_nodes if n['_class']==kind)
        nodes[:]=[n for n in nodes if n['_class']!=kind]
        nodes.append(replacement)
    # VRF 20.1 drops these valid blocks during ModelDoc recovery. Recover
    # them from the actual compiled model DATA instead of the document.
    from runtime_common import parse_kv3 as read_kv
    raw=(ROOT/'reports/v7_current_model_data.txt').read_text(encoding='utf-8-sig').split('--- Data for block "DATA" ---')[1]
    raw=re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),raw,flags=re.S)
    compiled=read_kv(raw);metadata=read_kv(compiled['m_modelInfo']['m_keyValueText'])
    game_data=next(n for n in nodes if n['_class']=='GameDataList')['children']
    for key in ('AttachmentCameraData','TaggedSoundSettings_t','cloth_ground_plane'):
        if key in metadata:
            game_data[:]=[n for n in game_data if n.get('game_class')!=key]
            game_data.append({'_class':'GenericGameData','name':'','game_class':key,'game_keys':metadata[key]})
nodes[:]=[n for n in nodes if n['_class'] not in ('BodyGroupList','LODGroupList')]
next(n for n in nodes if n['_class']=='RenderMeshList')['children']=[{
    '_class':'RenderMeshFile','name':'invoker_rem_body','filename':'models/invoker_rem/invoker_rem_body.dmx'}]
if '--runtime' in sys.argv:
    paths=json.loads((ROOT/'config/runtime_bindings.json').read_text())
    graphs=next(n for n in nodes if n['_class']=='AnimGraph2List')['children']
    for entry in graphs:
        entry['filename']=paths['ui_graph'] if entry.get('name')=='ui' else paths['gameplay_graph']
    # Joint conversion follows Yelafree/DeadlockModBuilder RagdollJoints.
    phys_text=(ROOT/'reports/original_physics_data.txt').read_text(encoding='utf-8-sig').split('--- Data for block "PHYS" ---')[1]
    phys=parse_kv3(re.sub(r'#\[.*?\]','[]',phys_text,flags=re.S))
    joints=[]
    for joint in phys['m_joints']:
        assert joint['m_nType']==4, 'Unsupported original physics joint type'
        frame=joint['m_Frame1']; x,y,z,w=frame[4:8]
        m00=1-2*(y*y+z*z); m01=2*(x*y-z*w)
        m10=2*(x*y+z*w); m11=1-2*(x*x+z*z)
        m20=2*(x*z-y*w); m21=2*(y*z+x*w); m22=1-2*(x*x+y*y)
        pitch=math.asin(max(-1,min(1,-m20)))
        yaw=math.atan2(m10,m00) if abs(math.cos(pitch))>1e-9 else math.atan2(-m01,m11)
        roll=math.atan2(m21,m22) if abs(math.cos(pitch))>1e-9 else 0
        joints.append({'_class':'PhysicsJointConical',
            'parent_body':phys['m_boneNames'][joint['m_nBody1']],
            'child_body':phys['m_boneNames'][joint['m_nBody2']],
            'anchor_origin':frame[:3], 'anchor_angles':list(map(math.degrees,[pitch,yaw,roll])),
            'collision_enabled':joint['m_bEnableCollision'],
            'motion_resistance':'friction' if joint['m_flFriction']>0 else 'none',
            'friction':joint['m_flFriction'],
            'enable_swing_limit':joint['m_bEnableSwingLimit'],
            'swing_limit':math.degrees(joint['m_SwingLimit']['m_flMax']),
            'swing_offset_angle':[0,0,0],
            'enable_twist_limit':joint['m_bEnableTwistLimit'],
            'min_twist_angle':math.degrees(joint['m_TwistLimit']['m_flMin']),
            'max_twist_angle':math.degrees(joint['m_TwistLimit']['m_flMax'])})
    nodes[:]=[n for n in nodes if n['_class']!='PhysicsJointList']
    nodes.append({'_class':'PhysicsJointList','children':joints})
    if (ROOT/'config/runtime_garments.json').exists():
        from runtime_cloth import cloth_node
        nodes[:]=[n for n in nodes if n['_class'] not in ('Softbody','ClothShapeList')]
        nodes.extend(cloth_node())
    if (ROOT/'config/runtime_dragon_drag.json').exists():
        from runtime_dragon_physics import dragon_physics,append_dragon_bone_nodes
        append_dragon_bone_nodes(nodes)
        nodes.append(dragon_physics())
    if (ROOT/'config/runtime_dragon_life.json').exists():
        life=json.loads((ROOT/'config/runtime_dragon_life.json').read_text())
        constraints=next(n for n in nodes if n['_class']=='AnimConstraintList')['children']
        for item in life['bank']:
            constraints.append({'_class':'AnimConstraintDotToMorph','m_sBoneName':item['guide_bone'],
                'm_sTargetBoneName':item['target_bone'],'m_sMorphChannelName':item['name'],'m_flRemap':[0.,90.,1.,0.],
                'children':[{'_class':'AnimConstraintBoneInput','parent_bone':item['guide_bone'],'weight':1.,
                             'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]}]})

def serialize(value,level=0):
    indent='\t'*level
    if isinstance(value,dict):
        return '{\n'+'\n'.join('\t'*(level+1)+k+' = '+serialize(v,level+1) for k,v in value.items())+'\n'+indent+'}'
    if isinstance(value,list):return '[\n'+'\n'.join('\t'*(level+1)+serialize(v,level+1)+',' for v in value)+'\n'+indent+']'
    if isinstance(value,str) and value.startswith('scripts/tagged_sounds/'):
        return 'resource:'+json.dumps(value)
    return json.dumps(value,ensure_ascii=False)

target=ROOT/'staging/content/models/heroes_wip/familiar/familiar_wip.vmdl'
target.parent.mkdir(parents=True,exist_ok=True)
header=original.read_text(encoding='utf-8-sig').split('-->',1)[0]+'-->'
target.write_text(header+'\n'+serialize(data)+'\n',encoding='utf-8')
assert parse_kv3(target.read_text())==data
dependencies=[]
source_nodes=next(n for n in nodes if n['_class']=='AnimationList').get('children',[])+next(n for n in nodes if n['_class']=='PhysicsShapeList').get('children',[])
for node in source_nodes:
    path=node.get('source_filename','') or node.get('filename','')
    if path.endswith('.dmx'):
        source=ROOT/'assets/rem/modeldoc'/Path(path).name
        destination=ROOT/'staging/content'/path
        if source.exists():
            destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source,destination)
        dependencies.append({'path':path,'present':source.exists()})
report={'modeldoc':str(target.relative_to(ROOT)),'status':'Uncompiled candidate; materials and animation integration incomplete.',
        'preserved_nodes':[n['_class'] for n in nodes if n['_class']!='RenderMeshList'],
        'removed':'Original render meshes, alternate bodygroups and LOD mesh references.',
        'animation_sources':dependencies,
        'warnings':['Candidate retains stock Rem graph references; custom body/facial tracks are not wired.',
                    'Orb DMX sources require attached-model integration; they are not silently merged into the 283-bone Rem rig.',
                    'Custom .vmat sources must be authored before compiling.',
                    'Physics joints lost during decompile must be checked/restored from the original compiled resource.']}
if '--runtime' in sys.argv:
    report.update(status='Runtime ModelDoc source; compilation and client verification tracked separately.',
                  warnings=['Runtime facial morph application, stock-pose neck/clearance, camera and ragdoll need in-game testing.'],
                  restored_physics_joints=len(joints))
(ROOT/'staging/modeldoc_candidate.json').write_text(json.dumps(report,indent=2))
print('MODELDOC CANDIDATE PREPARED',len(dependencies),'animation dependencies')
