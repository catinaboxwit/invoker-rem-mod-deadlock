"""Update existing orb and facial deliverables without rebuilding body motion."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from orb_layout import arrange
from facial_export import bake_export
from facial_data import load_references
from orb_clearance import secure

report=json.loads((ROOT/'reports/idle_orbs_neck.json').read_text())
dims=report['candle_reference_dimensions']
out=ROOT/'assets/rigged'
result_path=ROOT/'reports/orb_palm_layout.json'
results={x['scene']:x for x in json.loads(result_path.read_text())} if result_path.exists() else {}
filenames=('invoker_rem_orbs.blend',) if '--orb-stage-only' in sys.argv else ('invoker_rem_orbs.blend','invoker_rem_faces.blend')
for filename in filenames:
    bpy.ops.wm.open_mainfile(filepath=str(out/filename))
    scene=bpy.context.scene
    rig=bpy.data.objects['Rem_Rig']
    default=bpy.data.actions['Invoker_Idle_Claw_Orbs']
    rig.animation_data.action=default
    rig.animation_data.action_slot=default.slots[0]
    layout=arrange(dims,696)
    clearance=secure()
    print('HAND CLEARANCE',filename,clearance,flush=True)
    anchor=bpy.data.objects['Orb_Claw_Anchor']
    samples=[]
    for frame in range(0,697,29):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        groups=[]
        inverse=anchor.matrix_world.inverted()
        graph=bpy.context.evaluated_depsgraph_get()
        for orb in ('Quas','Wex','Exort'):
            arm=bpy.data.objects['Orb_'+orb+'_Rig']
            points=[]
            for mesh in bpy.data.collections['Quas Wex Exort - animated candle replacement'].objects:
                if mesh.type!='MESH' or not any(m.type=='ARMATURE' and m.object==arm for m in mesh.modifiers):continue
                obj=mesh.evaluated_get(graph)
                data=obj.to_mesh()
                transform=inverse@obj.matrix_world
                points.extend(transform@v.co for v in data.vertices)
                obj.to_mesh_clear()
            center=Vector([(min(p[i] for p in points)+max(p[i] for p in points))*.5 for i in range(3)])
            assert abs(center.z)<1e-5,(frame,orb,center.z)
            groups.append((center,points))
        gaps=[]
        for i,j in ((0,1),(0,2),(1,2)):
            axis=(groups[j][0]-groups[i][0]).normalized()
            gap=min(p.dot(axis) for p in groups[j][1])-max(p.dot(axis) for p in groups[i][1])
            assert gap>.002,(frame,i,j,gap)
            gaps.append(gap)
        allpoints=[p for _,points in groups for p in points]
        occupied=[max(p[i] for p in allpoints)-min(p[i] for p in allpoints) for i in range(3)]
        assert all(occupied[i]<=dims[i] for i in range(3))
        samples.append({'frame':frame,'minimum_orb_gap':min(gaps),'dimensions':occupied})
    scene.frame_set(0)
    palm=rig.matrix_world@((rig.pose.bones['hand_R'].head+rig.pose.bones['finger_middle_0_R'].head)*.5)
    assert abs(anchor.matrix_world.translation.z-palm.z)<1e-5
    if filename=='invoker_rem_faces.blend':
        morph,_=load_references(ROOT)
        for name,target in [('Invoker_Idle_Claw_Orbs','invoker_idle_faces.glb'),('Invoker_Facial_Action_Showcase','invoker_facial_action_demo.glb')]:
            action=bpy.data.actions[name]
            bake_export(rig,bpy.data.objects['Invoker_Body'],(action,action.slots[0]),round(action.frame_range[1]),out/target,morph)
        rig.animation_data.action=default
        rig.animation_data.action_slot=default.slots[0]
        scene.frame_end=696
        scene.frame_set(0)
        camera=bpy.data.objects['Review camera']
        previous=(camera.location.copy(),camera.rotation_euler.copy(),camera.data.ortho_scale)
        camera.location=palm+Vector((.8,-2,.55))
        camera.rotation_euler=(palm+Vector((0,-.04,0))-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale=.63
        scene.render.resolution_x=1100
        scene.render.resolution_y=1100
        scene.render.filepath=str(out/'previews/claw_orbs_closeup.png')
        bpy.ops.render.render(write_still=True)
        camera.location,camera.rotation_euler,camera.data.ortho_scale=previous
    else:
        bpy.ops.object.select_all(action='DESELECT')
        rig.select_set(True)
        for name in ('Invoker on Rem','Quas Wex Exort - animated candle replacement'):
            for obj in bpy.data.collections[name].objects:obj.select_set(True)
        bpy.context.view_layer.objects.active=rig
        bpy.ops.export_scene.gltf(filepath=str(out/'invoker_rem_orbs_idle.glb'),export_format='GLB',use_selection=True,
            export_skins=True,export_animations=True,export_animation_mode='ACTIVE_ACTIONS',export_force_sampling=True,export_morph_animation=False)
    scene.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/filename))
    results[filename]={'scene':filename,'layout':layout,'clearance':clearance,'samples':samples}
result_path.write_text(json.dumps(list(results.values()),indent=2))
report['orb_layout']=layout
for entry in report['orbs']:
    entry['scale']*=layout['orb_diameter']/entry['max_model_diameter']
    entry['max_model_diameter']=layout['orb_diameter']
(ROOT/'reports/idle_orbs_neck.json').write_text(json.dumps(report,indent=2))
print('PALM LEVEL ORBS SAVED AND VALIDATED',flush=True)
