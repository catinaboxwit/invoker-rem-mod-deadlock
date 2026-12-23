"""Trigger a facial reaction over the current body action in Blender.

This is a preview-layer helper. Runtime Deadlock event integration is separate.
"""
import bpy

EVENTS={'ranged':('FaceEvent_Ranged',50),'cast':('FaceEvent_Cast',70),
        'damage':('FaceEvent_DamageLight',100),'damage_heavy':('FaceEvent_DamageHeavy',110)}


def trigger(kind,frame=None,rig=None):
    rig=rig or bpy.data.objects['Rem_Rig']
    frame=bpy.context.scene.frame_current if frame is None else frame
    name,priority=EVENTS[kind]
    rig.animation_data_create()
    data=rig.animation_data
    for track in data.nla_tracks:
        if track.name.startswith('Face event '):
            for strip in track.strips:
                if not strip.mute and strip.frame_start<=frame<strip.frame_end:
                    if strip.action.get('face_priority',0)>priority:
                        return None
                    if strip.frame_start<frame:strip.frame_end=frame
                    else:strip.mute=True
    if data.action:
        action,slot=data.action,data.action_slot
        track=data.nla_tracks.new()
        track.name='Body beneath facial event'
        strip=track.strips.new(action.name,round(action.frame_range[0]),action)
        strip.action_slot=slot
        data.action=None
    action=bpy.data.actions[name]
    track=data.nla_tracks.new()
    track.name=f'Face event {kind}'
    strip=track.strips.new(name,frame,action)
    strip.action_slot=action.slots[0]
    strip.extrapolation='NOTHING'
    strip.blend_type='REPLACE'
    strip.blend_in=2
    strip.blend_out=min(8,(action.frame_range[1]-action.frame_range[0])*.3)
    bpy.context.scene.frame_set(frame)
    return strip
