"""Expose original persona controllers and drive the surviving facial shapes."""
import re
import bpy
from facial_data import flex_expressions

PREFIX='FaceCTL_'


def setup(rig,body,morph):
    keys=body.data.shape_keys
    names=[x['m_name'] for x in morph['m_morphDatas'] if x['m_name']]
    assert len(keys.key_blocks)-1==len(names),(len(keys.key_blocks),len(names))
    for key,name in zip(list(keys.key_blocks)[1:],names):
        key.name=name
        key.slider_min=0
        key.slider_max=1
    for c in morph['m_FlexControllers']:
        name=PREFIX+c['m_szName']
        rig[name]=0.0
        rig.id_properties_ui(name).update(min=c['min'],max=c['max'],soft_min=c['min'],soft_max=c['max'],description='Original persona facial controller')
    expressions=flex_expressions(morph,physical=True)
    for name,expression in expressions.items():
        key=keys.key_blocks[name]
        try:key.driver_remove('value')
        except TypeError:pass
        driver=key.driver_add('value').driver
        driver.type='SCRIPTED'
        for i in sorted({int(n) for n in re.findall(r'\bc(\d+)\b',expression)}):
            variable=driver.variables.new()
            variable.name=f'c{i}'
            variable.type='SINGLE_PROP'
            variable.targets[0].id=rig
            variable.targets[0].data_path=f'["{PREFIX}{morph["m_FlexControllers"][i]["m_szName"]}"]'
        driver.expression=f'max(0,min(1,{expression}))'
    return keys


def set_controls(rig,morph,normalized,frame=None):
    for c in morph['m_FlexControllers']:
        name=PREFIX+c['m_szName']
        rig[name]=c['min']+(c['max']-c['min'])*normalized[c['m_szName']]
        if frame is not None:rig.keyframe_insert(f'["{name}"]',frame=frame,group='Persona face')
    rig.update_tag()
    scene=bpy.context.scene
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
    bpy.context.view_layer.update()
