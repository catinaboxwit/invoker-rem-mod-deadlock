"""Observe whole-mesh deformation from unmodified game clips; no graph emulation."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];scene=bpy.context.scene
p=ROOT/'assets/compiled_review/v8_stock_motion.gltf';d=json.loads(p.read_text())
for a in d['animations']:a['name']=a['name'].replace('\\','/').split('/')[-1]
short=p.with_name('v8_stock_motion_short.gltf');short.write_text(json.dumps(d))
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(short))
rig=next(o for o in scene.objects if o.type=='ARMATURE');mesh=max((o for o in scene.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
actions={s.action.name:(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips}
groups={g.index:g.name for g in mesh.vertex_groups}
regions={n:[] for n in ('foot_L','foot_R','hand_R','head','neck','chest','cape','sleeves')}
for v in mesh.data.vertices:
    weights={groups[g.group]:g.weight for g in v.groups}
    for label,bone in [('foot_L','ankle_L'),('foot_R','ankle_R'),('hand_R','hand_R'),('head','head'),('neck','neck_0'),('chest','spine_3')]:
        if weights.get(bone,0)>(.2 if label=='neck' else .75):regions[label].append(v.index)
    for label,prefix in [('cape','iv_cloth_cape_'),('sleeves','iv_cloth_sleeve_')]:
        if sum(w for n,w in weights.items() if n.startswith(prefix))>.25:regions[label].append(v.index)
assert all(regions.values()),{k:len(v) for k,v in regions.items()}
report=[]
for name in ('weapon_stand_idle','weapon_run_n','ability_stand_cast'):
    action,slot=actions[name];rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=slot
    points={n:[] for n in regions};angles={n:[] for n in ('head','neck_0','spine_3','arm_upper_R','leg_upper_L','leg_upper_R')}
    first,last=action.frame_range
    for i in range(25):
        f=first+(last-first)*i/24;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
        ev=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());data=ev.to_mesh();root=rig.matrix_world@rig.pose.bones['root_motion'].head
        for label,ids in regions.items():points[label].append(sum((ev.matrix_world@data.vertices[j].co for j in ids),Vector())/len(ids)-root)
        for bone in angles:angles[bone].append((rig.matrix_world@rig.pose.bones[bone].matrix).to_quaternion())
        ev.to_mesh_clear()
    movement={n:max((a-b).length for a in values for b in values) for n,values in points.items()}
    def shortest(a,b):
        angle=a.rotation_difference(b).angle
        return min(angle,2*math.pi-angle)
    rotations={n:max(shortest(a,b) for a in values for b in values) for n,values in angles.items()}
    if name=='weapon_run_n':assert min(movement['foot_L'],movement['foot_R'])>.1,movement
    report.append({'stock_clip':name,'rendered_region_centroid_excursion_m':movement,'world_bone_rotation_excursion_rad':rotations})
out={'passed':True,'source':'Compiled no-procedural Invoker model plus unmodified installed-game Rem clips','regions_vertex_counts':{k:len(v) for k,v in regions.items()},'clips':report,'live_game_graph_executed':False,'physics_simulated':False}
(ROOT/'reports/v8_stock_mesh_deformation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
