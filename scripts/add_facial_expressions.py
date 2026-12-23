"""Restore persona facial controls, author action cues and export review assets."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from facial_data import load_references,flex_weights
from facial_presets import PersonaFaces,smooth,blend
from facial_rig import setup,set_controls,PREFIX

OUT=ROOT/'assets/rigged'
PREVIEW=OUT/'previews'
REPORTS=ROOT/'reports'
scene=bpy.context.scene
scene.render.fps=30
rig=bpy.data.objects['Rem_Rig']
body=bpy.data.objects['Invoker_Body']
rig_world=rig.matrix_world.copy()
signature=[(b.name,b.parent.name if b.parent else None,[v for row in b.matrix_local for v in row]) for b in rig.data.bones]
morph,scenes=load_references(ROOT)
faces=PersonaFaces(morph,scenes)
keys=setup(rig,body,morph)
body_bindings={a.name:(a,a.slots[0]) for a in bpy.data.actions if a.slots and (a.name.startswith(('Invoker_Run_','Invoker_Ranged_','models/heroes_wip/familiar/clips/')) or a.name=='Invoker_Idle_Claw_Orbs')}
default_binding=body_bindings['Invoker_Idle_Claw_Orbs']
neck_cap=json.loads((REPORTS/'idle_orbs_neck.json').read_text())['neck_vertical_cap']


def reset():
    rig.animation_data_clear()
    rig.matrix_world=rig_world
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()


def play(binding,frame):
    rig.animation_data_create()
    rig.animation_data.action,rig.animation_data.action_slot=binding
    whole=math.floor(frame)
    scene.frame_set(whole,subframe=frame-whole)
    bpy.context.view_layer.update()


def neck_limit():
    h=rig_world@rig.pose.bones['head'].head
    n=rig_world@rig.pose.bones['neck_0'].head
    excess=max(0,h.z-n.z-neck_cap)
    if excess:
        matrix=rig_world@rig.pose.bones['head'].matrix
        matrix.translation.z-=excess
        rig.pose.bones['head'].matrix=rig_world.inverted()@matrix
        bpy.context.view_layer.update()


# Bring in authentic Rem casting and a heavy-hit body reaction for face cues.
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/rem/facial_action_reference/rem_face_actions.gltf'))
imported=list(set(bpy.data.objects)-before)
reference=next(o for o in imported if o.type=='ARMATURE')
extra={}
for track in reference.animation_data.nla_tracks:
    for strip in track.strips:
        extra[strip.action.name]=(strip.action,strip.action_slot)
names={'ability_stand_cast':'Rem_Cast_Stand','ability_hit_the_sack_toss':'Rem_Cast_SackToss','knockdown_small':'Rem_Damage_KnockdownSmall'}
for suffix,new_name in names.items():
    action,slot=next(v for n,v in extra.items() if n.endswith('/'+suffix))
    action.name=new_name
    action.use_fake_user=True
    body_bindings[new_name]=(action,slot)
for o in imported:bpy.data.objects.remove(o,do_unlink=True)


def kind_for(name):
    if name.startswith('Invoker_Ranged_'):return 'ranged'
    if name.startswith('Rem_Cast_'):return 'cast'
    if name.startswith('Rem_Damage_'):return 'damage_heavy'
    if 'melee_' in name:return 'ranged'
    if 'Run_' in name or 'run_' in name or 'dash_' in name or 'jump_' in name:return 'move'
    return 'idle'


body_profiles=[]
for name,binding in body_bindings.items():
    reset()
    action,slot=binding
    rig.animation_data_create()
    rig.animation_data.action,rig.animation_data.action_slot=binding
    first,last=[round(v) for v in action.frame_range]
    kind=kind_for(name)
    for frame in range(first,last+1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        if name in names.values():
            neck_limit()
            for prop in ('location','rotation_quaternion','scale'):
                rig.pose.bones['head'].keyframe_insert(prop,frame=frame,group='head')
        pose=faces.event(kind,frame/30,(frame-first)/max(1,last-first))
        set_controls(rig,morph,pose,frame=frame)
    action['face_profile']=kind
    action['face_peak_frame']=round(first+(last-first)*.45)
    body_profiles.append({'action':name,'profile':kind,'first_frame':first,'last_frame':last})
    print('FACIAL TRACKS',name,kind,flush=True)

# Named, reusable facial actions contain only facial controller channels.
reset()
library={}
for prefix,poses in [('FacePose_',faces.presets),('FaceSource_',faces.sources)]:
    for name,pose in poses.items():
        action=bpy.data.actions.new(prefix+name)
        action.use_fake_user=True
        rig.animation_data_create()
        rig.animation_data.action=action
        for f in (0,20):set_controls(rig,morph,pose,frame=f)
        action.asset_mark()
        action.asset_data.description='Persona facial-controller pose; apply above body animation as a facial layer.'
        library[action.name]=(action,rig.animation_data.action_slot)

event_specs={'ranged':('FaceEvent_Ranged',45,50),'cast':('FaceEvent_Cast',60,70),
             'damage':('FaceEvent_DamageLight',30,100),'damage_heavy':('FaceEvent_DamageHeavy',45,110)}
events={}
for kind,(name,duration,priority) in event_specs.items():
    action=bpy.data.actions.new(name)
    action.use_fake_user=True
    action['face_priority']=priority
    rig.animation_data.action=action
    for frame in range(duration+1):set_controls(rig,morph,faces.event(kind,frame/30,frame/duration),frame=frame)
    events[kind]={'action':name,'priority':priority,'duration_seconds':duration/30,'fade_in_frames':2,'fade_out_frames':min(8,duration*.3)}

# Bake an explicit action demonstration: idle -> ranged -> cast -> light hit ->
# knockdown pain -> recovery. The default saved action remains the quiet idle.
segments=[{'start':90,'end':149,'action':'Invoker_Ranged_03','label':'Ranged attack'},
          {'start':210,'end':269,'action':'Rem_Cast_Stand','label':'Ability cast'},
          {'start':330,'end':359,'event':'damage','label':'Light damage'},
          {'start':390,'end':437,'action':'Rem_Damage_KnockdownSmall','label':'Heavy damage'}]
demo_last=510
snapshots=[]


def snapshot(binding,frame):
    reset()
    play(binding,frame)
    return ({p.name:p.matrix_basis.copy() for p in rig.pose.bones},
            {c['m_szName']:(rig[PREFIX+c['m_szName']]-c['min'])/(c['max']-c['min']) for c in morph['m_FlexControllers']})


for frame in range(demo_last+1):
    state,controls=snapshot(default_binding,frame)
    for segment in segments:
        if not segment['start']<=frame<=segment['end']:continue
        phase=(frame-segment['start'])/(segment['end']-segment['start'])
        if 'event' in segment:
            controls=faces.event(segment['event'],frame/30,phase)
        else:
            binding=body_bindings[segment['action']]
            a,b=binding[0].frame_range
            other,other_controls=snapshot(binding,a+(b-a)*phase)
            amount=smooth(0,.15,phase)*(1-smooth(.82,1,phase))
            state={n:state[n].lerp(other[n],amount) for n in state}
            controls=blend(controls,other_controls,amount)
    snapshots.append((state,controls))
reset()
demo=bpy.data.actions.new('Invoker_Facial_Action_Showcase')
demo.use_fake_user=True
rig.animation_data_create()
rig.animation_data.action=demo
demo_bones=set()
for mesh in bpy.data.collections['Invoker on Rem'].objects:
    if mesh.type!='MESH':continue
    for group in mesh.vertex_groups:
        b=rig.data.bones[group.name]
        while b:
            demo_bones.add(b.name)
            b=b.parent
for frame,(state,controls) in enumerate(snapshots):
    for p in rig.pose.bones:
        p.rotation_mode='QUATERNION'
        p.matrix_basis=state[p.name]
    # Blending two capped poses can extend the neck. Constrain the evaluated
    # result before recording it, with the full parent chain already updated.
    bpy.context.view_layer.update()
    neck_limit()
    for p in rig.pose.bones:
        if p.name in demo_bones:
            for prop in ('location','rotation_quaternion','scale'):
                p.keyframe_insert(prop,frame=frame,group=p.name)
    set_controls(rig,morph,controls,frame=frame)
demo_binding=(demo,rig.animation_data.action_slot)
demo['facial_cues']=json.dumps(segments)
print('BAKED FACIAL ACTION SHOWCASE',flush=True)
from orb_clearance import secure
clearance=secure()
(REPORTS/'orb_clearance_facial.json').write_text(json.dumps(clearance,indent=2))
print('SECURED ORB HAND CLEARANCE',clearance,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'facial_authoring_checkpoint.blend'))


def bake_export(binding,last,path):
    from facial_export import bake_export as export_face
    return export_face(rig,body,binding,last,path,morph)


idle_last=round(default_binding[0].frame_range[1])
exports=[bake_export(default_binding,idle_last,OUT/'invoker_idle_faces.glb'),
         bake_export(demo_binding,demo_last,OUT/'invoker_facial_action_demo.glb')]

runpy.run_path(str(ROOT/'scripts/finalize_facial_review.py'))['finish']()
