"""Validate the saved facial rig, action layering, and portable morph animation."""
import json
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from facial_data import load_references, flex_weights
from facial_rig import PREFIX
from facial_preview import trigger
from finalize_facial_review import glb_summary

morph,scenes=load_references(ROOT)
rig=bpy.data.objects['Rem_Rig']
keys=bpy.data.objects['Invoker_Body'].data.shape_keys
original=json.loads((ROOT/'reports/rem.json').read_text())['armatures'][0]['bones']
assert len(rig.data.bones)==283
assert {b.name:b.parent.name if b.parent else None for b in rig.data.bones}=={b['name']:b['parent'] for b in original}
assert max((rig.matrix_world@rig.data.bones[b['name']].head_local-Vector(b['head'])).length for b in original)<1e-5
assert len(keys.key_blocks)==51 and len(keys.animation_data.drivers)==50
assert all(f.driver.is_valid and f.driver.is_simple_expression for f in keys.animation_data.drivers)
assert len(scenes)==13
manifest=json.loads((ROOT/'config/facial_events.json').read_text())
cap=json.loads((ROOT/'reports/idle_orbs_neck.json').read_text())['neck_vertical_cap']

def select(name):
    rig.animation_data_clear()
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    rig.animation_data_create()
    action=bpy.data.actions[name]
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    return action

def sample(frame):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    normalized={c['m_szName']:(rig[PREFIX+c['m_szName']]-c['min'])/(c['max']-c['min']) for c in morph['m_FlexControllers']}
    expected=flex_weights(morph,normalized)
    assert max(abs(keys.key_blocks[n].value-max(0,min(1,v))) for n,v in expected.items())<1e-4
    return {k.name:k.value for k in list(keys.key_blocks)[1:]}

neck=[]
for binding in manifest['body_bindings']+[{'action':'Invoker_Facial_Action_Showcase'}]:
    action=select(binding['action'])
    bag=action.layers[0].strips[0].channelbag(rig.animation_data.action_slot)
    assert sum(f.data_path.startswith('["FaceCTL_') for f in bag.fcurves)==40
    first,last=map(round,action.frame_range)
    frames=range(first,last+1,1 if action.name=='Invoker_Facial_Action_Showcase' else 3)
    for frame in frames:
        sample(frame)
        length=(rig.matrix_world@rig.pose.bones['head'].head).z-(rig.matrix_world@rig.pose.bones['neck_0'].head).z
        neck.append(length)
        assert length<=cap+1e-4,(action.name,frame,length,cap)

select('Invoker_Idle_Claw_Orbs')
idle=sample(0)
blink=sample(20)
assert idle['neutral_closed']==1 and idle['jawOpen']==0
assert idle['upperLipsPart']==0 and idle['lowerLipsPart']==0
assert idle['eyeClosed']<.01 and blink['eyeClosed']>.99
assert sample(40)['eyeClosed']<.01
sample(106)
before={p.name:p.matrix.copy() for p in rig.pose.bones}
strip=trigger('damage',frame=100)
assert strip is not None
reaction=sample(106)
assert max(abs(p.matrix[i][j]-before[p.name][i][j]) for p in rig.pose.bones for i in range(4) for j in range(4))<1e-5
assert reaction['noseWrinkler']>.3 and reaction['eyeClosed']>.5,reaction
assert trigger('ranged',frame=106) is None
recovered=sample(132)
assert recovered['noseWrinkler']<.01 and recovered['neutral_closed']==1

exports=[]
for name in ('invoker_idle_faces.glb','invoker_facial_action_demo.glb'):
    path=ROOT/'assets/rigged'/name
    summary=glb_summary(path)
    assert summary['morphs']==50 and summary['changed_morphs']>=10 and summary['weight_channels']==1
    raw=path.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+size])
    assert len(doc['meshes'])==9 and sorted(len(s['joints']) for s in doc['skins'])==[7,7,7,283]
    assert len(doc['animations'])==1
    assert all('uri' not in im for im in doc['images'])
    animation=doc['animations'][0]
    channel=next(c for c in animation['channels'] if c['target']['path']=='weights')
    accessor=doc['accessors'][animation['samplers'][channel['sampler']]['output']]
    view=doc['bufferViews'][accessor['bufferView']]
    values=struct.unpack_from('<'+'f'*accessor['count'],raw,28+size+view.get('byteOffset',0)+accessor.get('byteOffset',0))
    assert min(values)>=0 and max(values)<=1
    mesh=next(m for m in doc['meshes'] if len(m['primitives'][0].get('targets',[]))==50)
    names=mesh['extras']['targetNames']
    if name=='invoker_idle_faces.glb':
        assert values[names.index('neutral_closed')]==1
        eyelids=values[names.index('eyeClosed')::50]
        assert max(eyelids)>.99 and min(eyelids)<.01
    exports.append(summary)

result={'rem_bones':283,'rest_positions_and_hierarchy_match':True,'source_scenes':13,
        'controllers':40,'driven_morphs':50,'body_profiles':len(manifest['body_bindings']),
        'neck_samples':len(neck),'maximum_neck_vertical_length':max(neck),
        'closed_idle_and_blinks':True,'damage_priority_and_recovery':True,'exports':exports}
(ROOT/'reports/facial_validation.json').write_text(json.dumps(result,indent=2))
print('FACIAL VALIDATION PASSED',json.dumps(result))
