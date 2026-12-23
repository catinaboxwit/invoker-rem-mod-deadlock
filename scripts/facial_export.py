"""Bake canonical controller curves to portable morph tracks for glTF export."""
import bpy
from mathutils import Matrix
from facial_data import flex_weights
from facial_rig import setup,PREFIX


def bake_export(rig,body,binding,last,path,morph):
    rig.animation_data_clear()
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    rig.animation_data_create()
    rig.animation_data.action,rig.animation_data.action_slot=binding
    keys=body.data.shape_keys
    bag=binding[0].layers[0].strips[0].channelbag(binding[1])
    curves={f.data_path:f for f in bag.fcurves}
    values=[]
    for frame in range(last+1):
        normalized={}
        for c in morph['m_FlexControllers']:
            path_key=f'["{PREFIX}{c["m_szName"]}"]'
            physical=curves[path_key].evaluate(frame)
            normalized[c['m_szName']]=(physical-c['min'])/(c['max']-c['min'])
        weights=flex_weights(morph,normalized)
        values.append([max(0,min(1,weights[k.name])) for k in list(keys.key_blocks)[1:]])
    for key in list(keys.key_blocks)[1:]:key.driver_remove('value')
    action=bpy.data.actions.new('FaceBake_'+path.stem)
    keys.animation_data.action=action
    for frame,row in enumerate(values):
        for key,value in zip(list(keys.key_blocks)[1:],row):
            key.value=value
            key.keyframe_insert('value',frame=frame,group='Facial morphs')
    scene=bpy.context.scene
    scene.frame_start=0
    scene.frame_end=last
    scene.frame_set(0)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    for name in ['Invoker on Rem','Quas Wex Exort - animated candle replacement']:
        for obj in bpy.data.collections[name].objects:obj.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
        export_skins=True,export_animations=True,export_animation_mode='ACTIVE_ACTIONS',
        export_force_sampling=True,export_morph_animation=True)
    keys.animation_data.action=None
    bpy.data.actions.remove(action)
    setup(rig,body,morph)
    scene.frame_set(0)
    return {'file':str(path),'morphs':50,'changed_morphs':sum(max(r[i] for r in values)-min(r[i] for r in values)>1e-4 for i in range(50))}
