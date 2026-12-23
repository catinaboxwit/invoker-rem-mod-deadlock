"""Export authored skeletal actions plus evaluated facial float channels to DMX."""
import json
import math
import re
import sys
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'tools/BlenderSource2Tools')]
import io_scene_valvesource2 as exporter
from io_scene_valvesource2 import datamodel,utils
from facial_data import load_references,flex_weights
exporter.register()
morph,_=load_references(ROOT)
specs=[('Invoker_Idle_Claw_Orbs','idle')]
if '--orbs-only' in sys.argv:specs=[('Invoker_Runtime_Orb_Loop','orbs')]
if '--double-jump-only' in sys.argv:specs=[('Invoker_DoubleJump_Tornado','double_jump')]
if '--dragon-only' in sys.argv:specs=[('Dragon_Alive_Idle','dragon_idle'),('Dragon_Alive_Move','dragon_move')]
if '--runs-only' in sys.argv:specs=[(f'Invoker_Run_{i:02}',f'run_{i:02}') for i in range(1,7)]
if '--all' in sys.argv:
    specs += [(f'Invoker_Run_{i:02}',f'run_{i:02}') for i in range(1,7)]
    specs += [(f'Invoker_Ranged_{i:02}',f'ranged_{i:02}') for i in range(1,8)]
    specs += [('Rem_Cast_Stand','cast_stand'),('Rem_Cast_SackToss','cast_sack'),('Rem_Damage_KnockdownSmall','damage_heavy')]
    specs += [('FaceEvent_DamageLight','face_damage'),('FaceEvent_Ranged','face_ranged'),('FaceEvent_Cast','face_cast')]
OUT=ROOT/'staging/content/models/invoker_rem/clips'
if '--output-dir' in sys.argv:OUT=Path(sys.argv[sys.argv.index('--output-dir')+1])
OUT.mkdir(parents=True,exist_ok=True)
results=[]
rig_world=bpy.data.objects['Rem_Rig'].matrix_world.copy()
for source_name,name in specs:
    scene=bpy.context.scene
    scene.vs.export_path=str(OUT)
    scene.vs.export_format='DMX'
    scene.vs.dmx_encoding='9'
    scene.vs.dmx_format='22_modeldoc'
    scene.vs.model_scale=39.37007874015748
    scene.vs.up_axis='Z'
    scene.vs.bone_swap_forward_axis=False
    scene.vs.export_keyframe_scale=False
    rig=bpy.data.objects['Rem_Rig']
    rig.vs.subdir='.'
    rig.hide_set(False)
    rig.animation_data_clear()
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    action=bpy.data.actions[source_name]
    bag=action.layers[0].strips[0].channelbag(action.slots[0])
    curves={f.data_path:f for f in bag.fcurves}
    if not any(path.startswith('["FaceCTL_') for path in curves):
        face_action=bpy.data.actions['Invoker_Idle_Claw_Orbs']
        bag=face_action.layers[0].strips[0].channelbag(face_action.slots[0])
        curves={f.data_path:f for f in bag.fcurves}
    first,last=map(round,action.frame_range)
    face=[]
    for frame in range(first,last+1):
        normalized={c['m_szName']:(curves[f'["FaceCTL_{c["m_szName"]}"]'].evaluate(frame)-c['min'])/(c['max']-c['min']) for c in morph['m_FlexControllers']}
        weights=flex_weights(morph,normalized)
        weights['neutral_open']=1-weights.pop('neutral_closed')
        face.append(weights)
    copy=action.copy()
    copy.name=name
    rig.animation_data_create()
    rig.animation_data.action=copy
    rig.animation_data.action_slot=copy.slots[0]
    rig.matrix_world=Matrix.Rotation(math.pi/2,4,'Z')@rig_world
    scene.frame_start=first
    scene.frame_end=last
    scene.frame_set(first)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.context.view_layer.update()
    utils.State.update_scene(scene)
    utils.make_export_list(scene)
    status=bpy.ops.export_scene.smd()
    path=OUT/(name+'.dmx')
    assert status=={'FINISHED'} and path.exists(),(name,status)
    data=datamodel.load(str(path))
    clips=[e for e in data.elements if e.type=='DmeChannelsClip']
    assert len(clips)==1,len(clips)
    clip=clips[0]
    for control in face[0]:
        channel=data.add_element(control+'_flex_channel','DmeChannel')
        channel['fromIndex']=0
        channel['toIndex']=0
        channel['toAttribute']='flexWeight'
        channel['toElement']=data.add_element(control,'DmElement')
        channel['toElement']['flexWeight']=0.0
        channel['mode']=3
        log=data.add_element(control+'_log','DmeFloatLog')
        layer=data.add_element(control+'_layer','DmeFloatLogLayer')
        layer['times']=datamodel.make_array([datamodel.Time(i/30) for i in range(len(face))],datamodel.Time)
        layer['values']=datamodel.make_array([max(0,min(1,p[control])) for p in face],float)
        log['layers']=datamodel.make_array([layer],datamodel.Element)
        channel['log']=log
        clip['channels'].append(channel)
    data.write(str(path),'binary',9)
    results.append({'source_action':source_name,'clip':name,'frames':len(face),'facial_channels':len(face[0])})
    print('RUNTIME DMX',name,len(face),'frames',flush=True)
report=ROOT/'reports/runtime_action_export.json'
previous={e['clip']:e for e in json.loads(report.read_text())} if report.exists() else {}
previous.update({e['clip']:e for e in results})
report.write_text(json.dumps(list(previous.values()),indent=2))
