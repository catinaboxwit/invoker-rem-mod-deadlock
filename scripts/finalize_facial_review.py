"""Render the expression collection and save the editable facial prototype."""
import json
import math
import runpy
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Vector


def glb_summary(path):
    raw=path.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    data=json.loads(raw[20:20+size])
    bin_offset=20+size+8
    mesh=next(m for m in data['meshes'] if len(m['primitives'][0].get('targets',[]))==50)
    count=len(mesh['primitives'][0]['targets'])
    anim=data['animations'][0]
    channel=next(c for c in anim['channels'] if c['target']['path']=='weights')
    sampler=anim['samplers'][channel['sampler']]
    accessor=data['accessors'][sampler['output']]
    view=data['bufferViews'][accessor['bufferView']]
    values=struct.unpack_from('<'+'f'*accessor['count'],raw,
        bin_offset+view.get('byteOffset',0)+accessor.get('byteOffset',0))
    changed=sum(max(values[i::count])-min(values[i::count])>1e-4 for i in range(count))
    return {'file':path.name,'morphs':count,'changed_morphs':changed,
            'weight_channels':sum(c['target']['path']=='weights' for c in anim['channels'])}


def finish():
    root=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root/'scripts'))
    from facial_data import load_references
    from facial_presets import PersonaFaces
    from facial_rig import set_controls
    from facial_preview import EVENTS
    morph,scenes=load_references(root)
    faces=PersonaFaces(morph,scenes)
    out=root/'assets/rigged'
    preview=out/'previews'
    scene=bpy.context.scene
    rig=bpy.data.objects['Rem_Rig']
    rig.animation_data_clear()
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    rig.animation_data_create()
    default=bpy.data.actions['Invoker_Idle_Claw_Orbs']
    rig.animation_data.action=default
    rig.animation_data.action_slot=default.slots[0]
    scene.frame_set(0)
    bpy.context.view_layer.update()
    camera=bpy.data.objects['Review camera']
    head=rig.matrix_world@rig.pose.bones['head'].head
    center=head+Vector((0,-.08,.13))
    camera.location=center+Vector((.9,-4,.35))
    camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=.65
    scene.render.resolution_x=900
    scene.render.resolution_y=900
    scene.cycles.samples=32
    scene.render.filepath=str(preview/'persona_closed_smile.png')
    bpy.ops.render.render(write_still=True)
    rig.animation_data.action=None
    chart=bpy.data.collections.new('Facial expression collection - review')
    scene.collection.children.link(chart)
    order=list(faces.presets)
    for index,name in enumerate(order):
        set_controls(rig,morph,faces.presets[name])
        offset=Vector(((index%5-2)*.62,0,(1-index//5)*.72))
        depsgraph=bpy.context.evaluated_depsgraph_get()
        for obj_name in ('Invoker_Body','Invoker_Hair'):
            obj=bpy.data.objects[obj_name].evaluated_get(depsgraph)
            data=obj.to_mesh()
            if obj_name=='Invoker_Body':
                selected=[p for p in data.polygons if data.materials[p.material_index].name.startswith('invoker_kid_head')]
                material=next(m for m in data.materials if m.name.startswith('invoker_kid_head'))
            else:
                selected=list(data.polygons)
                material=data.materials[0]
            polygons=[tuple(p.vertices) for p in selected]
            uvs=[[data.uv_layers.active.data[i].uv.copy() for i in p.loop_indices] for p in selected]
            used=sorted({i for p in polygons for i in p})
            remap={old:new for new,old in enumerate(used)}
            positions=[obj.matrix_world@data.vertices[i].co-head+offset for i in used]
            mesh=bpy.data.meshes.new(name+'_'+obj_name)
            mesh.from_pydata(positions,[],[tuple(remap[i] for i in p) for p in polygons])
            mesh.materials.append(material)
            mesh.update()
            uv=mesh.uv_layers.new(name='UVMap')
            for polygon,values in zip(mesh.polygons,uvs):
                for loop,value in zip(polygon.loop_indices,values):uv.data[loop].uv=value
            for p in mesh.polygons:p.use_smooth=True
            item=bpy.data.objects.new(name+'_'+obj_name,mesh)
            chart.objects.link(item)
            obj.to_mesh_clear()
        font=bpy.data.curves.new('Label '+name,'FONT')
        font.body=name.replace('_',' ')
        font.align_x='CENTER'
        font.size=.043
        text=bpy.data.objects.new(font.body,font)
        chart.objects.link(text)
        text.location=offset+Vector((0,-.28,-.25))
        text.rotation_euler=(math.pi/2,0,0)
    chart_objects=set(chart.objects)
    hidden={o:o.hide_render for o in scene.objects if o not in chart_objects and o.type=='MESH'}
    for o in hidden:o.hide_render=True
    light_data=bpy.data.lights.new('Expression chart soft light','AREA')
    light_data.energy=600
    light_data.size=5
    light=bpy.data.objects.new('Expression chart soft light',light_data)
    chart.objects.link(light)
    light.location=(0,-4,3)
    light.rotation_euler=(Vector((0,0,.4))-light.location).to_track_quat('-Z','Y').to_euler()
    camera.location=(0,-8,.52)
    camera.rotation_euler=(Vector((0,0,.52))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=3.32
    scene.render.resolution_x=1800
    scene.render.resolution_y=1000
    scene.render.filepath=str(preview/'persona_expression_collection.png')
    bpy.ops.render.render(write_still=True)
    for o,value in hidden.items():o.hide_render=value
    chart.hide_render=True
    chart.hide_viewport=True
    rig.animation_data.action=default
    rig.animation_data.action_slot=default.slots[0]
    scene.frame_start=0
    scene.frame_end=round(default.frame_range[1])
    scene.frame_set(0)
    camera.location=(2.6,-4,1.6)
    camera.rotation_euler=(Vector((0,.12,.70))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=1.95
    runpy.run_path(str(root/'scripts/prepare_review_scene.py'))['prepare']()
    original=json.loads((root/'reports/rem.json').read_text())['armatures'][0]
    assert {b.name:b.parent.name if b.parent else None for b in rig.data.bones}=={b['name']:b['parent'] for b in original['bones']}
    helper=bpy.data.texts.get('Facial preview helper') or bpy.data.texts.new('Facial preview helper')
    helper.clear()
    helper.write((root/'scripts/facial_preview.py').read_text())
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'invoker_rem_faces.blend'))
    catalog=faces.catalog()
    catalog['controller_definitions']=morph['m_FlexControllers']
    catalog['controller_space']='Catalog values are normalized; Blender FaceCTL properties use the original physical ranges.'
    (root/'assets/invoker_persona/expressions/facial_expression_library.json').write_text(json.dumps(catalog,indent=2))
    (root/'assets/invoker_persona/expressions/morph_metadata.json').write_text(json.dumps(morph,indent=2))
    body_profiles=[{'action':a.name,'profile':a['face_profile'],'first_frame':a.frame_range[0],'last_frame':a.frame_range[1]}
                   for a in bpy.data.actions if 'face_profile' in a]
    events={}
    for kind,(name,priority) in EVENTS.items():
        duration=bpy.data.actions[name].frame_range[1]
        events[kind]={'action':name,'priority':priority,'duration_seconds':duration/30,
                      'fade_in_frames':2,'fade_out_frames':min(8,duration*.3)}
    config=root/'config'
    config.mkdir(exist_ok=True)
    (config/'facial_events.json').write_text(json.dumps({'default':'Idle_Smile','events':events,'body_bindings':body_profiles,
        'runtime_status':'Blender action bindings and preview priorities implemented; Deadlock hooks and flex compilation pending.'},indent=2))
    report={'source_expression_scenes':len(scenes),'source_facial_controllers':len(morph['m_FlexControllers']),
        'usable_morphs':50,'named_presets':order,'body_profiles':body_profiles,'default_closed_lips':True,
        'events':events,'exports':[glb_summary(out/'invoker_idle_faces.glb'),glb_summary(out/'invoker_facial_action_demo.glb')],
        'demo_cues':json.loads(bpy.data.actions['Invoker_Facial_Action_Showcase']['facial_cues']),
        'rem_skeleton_unchanged':True,'curve_interpolation':'Bounded smoothstep approximation of source VCD ease curves.',
        'driver_rules':'Original MRPH operations with VCD per-track range conversion.',
        'remaining':['Deadlock event hooks for live damage/cast reactions.','Source 2 morph/controller compilation and game verification.']}
    (root/'reports/facial_expression_build.json').write_text(json.dumps(report,indent=2))
    print('FACIAL EXPRESSION BUILD COMPLETE',report['exports'],flush=True)


if __name__=='__main__':
    finish()
