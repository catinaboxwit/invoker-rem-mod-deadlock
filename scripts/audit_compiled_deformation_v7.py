"""Check actual compiled skinned vertices, without applying authoring actions."""
import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'assets/compiled_review/v6_motion.gltf';d=json.loads(p.read_text())
for a in d['animations']:a['name']=a['name'].replace('\\','/').split('/')[-1]
target=p.with_name('v7_motion_short.gltf');target.write_text(json.dumps(d))
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(target))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
mesh=max(meshes,key=lambda o:len(o.data.vertices));scene=bpy.context.scene
actions={s.action.name:(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips}
groups={n:mesh.vertex_groups.get(n) for n in ('ankle_L','ankle_R','hand_R')}
ids={n:[v.index for v in mesh.data.vertices if any(g.group==vg.index and g.weight>.75 for g in v.groups)] for n,vg in groups.items()}
assert all(len(v)>5 for v in ids.values())
results=[]
for name in ('run_01','double_jump','ranged_01','cast_stand'):
    action,slot=actions[name];rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=slot
    poses={n:[] for n in ids};first,last=action.frame_range
    for i in range(17):
        f=first+(last-first)*i/16;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
        ev=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());data=ev.to_mesh();pelvis=rig.matrix_world@rig.pose.bones['pelvis'].head
        for n,indices in ids.items():poses[n].append(sum((ev.matrix_world@data.vertices[j].co for j in indices),Vector())/len(indices)-pelvis)
        ev.to_mesh_clear()
    ranges={n:max((a-b).length for a in points for b in points) for n,points in poses.items()}
    assert max(ranges.values())>.05,(name,ranges)
    if name=='run_01':assert min(ranges[n] for n in ('ankle_L','ankle_R'))>.15
    results.append({'clip':name,'relative_vertex_centroid_excursion_m':ranges})
report={'passed':True,'compiled_mesh_and_compiled_clips_only':True,'game_graph_executed':False,'clips':results}
(ROOT/'reports/v7_compiled_deformation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
