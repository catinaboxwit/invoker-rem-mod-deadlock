"""Compare anatomical dragon skinning across stock melee and tail stress poses."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
ROOT=Path(__file__).resolve().parents[1]
rig=bpy.data.objects['Rem_Rig'];mesh=bpy.data.objects['Forged_Dragon_Pillow'];scene=bpy.context.scene
config=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
assert rig.data.bones[config['bones'][0]].parent.name=='hand_L'
assert all(g.name.startswith(('iv_drag_','iv_tail_skin_','iv_tail_round_')) for g in mesh.vertex_groups)
assert len(mesh.data.vertices)==config.get('mesh_vertices',3486)
for vertex in mesh.data.vertices:
    weights=[g.weight for g in vertex.groups if g.weight>1e-8]
    assert len(weights)<=4 and abs(sum(weights)-1)<1e-6
rig.animation_data_clear();rig.data.pose_position='REST';bpy.context.view_layer.update()
def points():
    evaluated=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());data=evaluated.to_mesh()
    result=[evaluated.matrix_world@v.co for v in data.vertices];evaluated.to_mesh_clear();return result
reference=points()
body_name=config.get('skin_bones',config['bones'])[-1]
body=[v.index for v in mesh.data.vertices if all(mesh.vertex_groups[g.group].name==body_name for g in v.groups if g.weight>1e-8)]
extremes=sorted({min(body,key=lambda i:reference[i][axis]) for axis in range(3)}|{max(body,key=lambda i:reference[i][axis]) for axis in range(3)})
pairs=[(a,b) for a in extremes for b in extremes if a<b and (reference[a]-reference[b]).length>.01]
rest_distances=[(reference[a]-reference[b]).length for a,b in pairs]
edges=[(e.vertices[0],e.vertices[1]) for e in mesh.data.edges]
lengths=[(reference[a]-reference[b]).length for a,b in edges]
rig.data.pose_position='POSE'
def evaluate(label):
    bpy.context.view_layer.update()
    for h in config.get('twist_helpers',[]):
        a=rig.pose.bones[h['left']].matrix.copy();b=rig.pose.bones[h['right']].matrix.copy()
        ra=rig.data.bones[h['left']].matrix_local.to_quaternion();rb=rig.data.bones[h['right']].matrix_local.to_quaternion()
        target=b.to_quaternion()@rb.inverted()@ra
        desired=a.to_quaternion().slerp(target,h['t']).to_matrix().to_4x4();desired.translation=a.translation.lerp(b.translation,h['t'])
        bone=rig.data.bones[h['name']]
        rig.pose.bones[h['name']].matrix_basis=bone.convert_local_to_pose(desired,bone.matrix_local,parent_matrix=a,parent_matrix_local=bone.parent.matrix_local,invert=True)
    bpy.context.view_layer.update();values=points()
    assert all(math.isfinite(v) for p in values for v in p)
    error=max(abs((values[a]-values[b]).length/d-1) for (a,b),d in zip(pairs,rest_distances))
    assert error<.0001,(label,error)
    segment_error=max(abs((rig.pose.bones[b].head-rig.pose.bones[a].head).length/d-1) for a,b,d in zip(config['bones'],config['bones'][1:],config['tail_segment_lengths_m']))
    assert segment_error<.0001,(label,segment_error)
    ratios=[(values[a]-values[b]).length/d for (a,b),d in zip(edges,lengths) if d>1e-5]
    return {'pose':label,'rigid_body_distance_error':error,'tail_bone_length_error':segment_error,'minimum_edge_ratio':min(ratios),'maximum_edge_ratio':max(ratios)}
rows=[]
for action in bpy.data.actions:
    if action.name.endswith(('/melee_quick_1','/melee_quick_2','/melee_start','/melee_hit')):
        rig.animation_data_clear()
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        first,last=map(round,action.frame_range)
        for frame in range(first,last+1):
            scene.frame_set(frame);rows.append(evaluate(action.name+':'+str(frame)))
rig.animation_data_clear()
for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
for angle in (-15,-8,0,8,15):
    for i,name in enumerate(config.get('skin_bones',config['bones'])[1:]):
        bone=rig.pose.bones[name];bone.rotation_mode='QUATERNION';bone.rotation_quaternion=Quaternion(Vector((0,1,0)),math.radians(angle)*(.5 if i%2 else 1))
    rows.append(evaluate('tail articulation '+str(angle)))
assert len(rows)>5,'No stock melee actions were found'
report={'passed':True,'mesh_vertices':len(reference),'rigid_body_vertices':len(body),'samples':len(rows),
        'worst_body_distance_error':max(r['rigid_body_distance_error'] for r in rows),
        'worst_tail_bone_length_error':max(r['tail_bone_length_error'] for r in rows),
        'minimum_edge_ratio':min(r['minimum_edge_ratio'] for r in rows),'maximum_edge_ratio':max(r['maximum_edge_ratio'] for r in rows),
        'poses':rows,'scope':'Original Rem melee skinning and FK tail articulation; not live engine physics.'}
(ROOT/'reports/dragon_drag_deformation_audit.json').write_text(json.dumps(report,indent=2))
print('DRAGON DEFORMATION AUDIT',json.dumps({k:v for k,v in report.items() if k!='poses'}),flush=True)
