"""User's tail revision: 1.4x girth, 2.5x free length, fixed hand grip."""
import bpy,json,math,runpy
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
rig=bpy.data.objects['Rem_Rig'];mesh=bpy.data.objects['Forged_Dragon_Pillow']
config=json.loads((ROOT/'config/history/runtime_dragon_drag_v4.json').read_text())
rig.animation_data_clear();rig.data.pose_position='REST'
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
names=config['bones'];old={n:rig.matrix_world@rig.data.bones[n].matrix_local for n in names}
lengths=[(old[b].translation-old[a].translation).length for a,b in zip(names,names[1:])]
length=sum(lengths)*2.5;shift=Vector((0,.45,-.05))
start=old[names[0]].translation;end=old[names[-1]].translation+shift
fractions=[0.]+[sum(lengths[:i])/sum(lengths) for i in range(1,5)]
def curve(t,bow):
    offset=Vector((bow,0,-.03))
    a=start.lerp(end,1/3)+offset;b=start.lerp(end,2/3)+offset
    return start*(1-t)**3+a*(3*t*(1-t)**2)+b*(3*t*t*(1-t))+end*t**3
lo,hi=0.,1.
for _ in range(50):
    bow=(lo+hi)/2;points=[curve(t,bow) for t in fractions]
    if sum((b-a).length for a,b in zip(points,points[1:]))<length:lo=bow
    else:hi=bow
points=[curve(t,(lo+hi)/2) for t in fractions];new={};up=old[names[0]].to_3x3().col[1].copy()
for i,name in enumerate(names):
    if i==4:
        m=old[name].copy();m.translation+=shift
    else:
        x=(points[i+1]-points[i]).normalized();up=(up-x*up.dot(x)).normalized()
        m=Matrix((x,up,x.cross(up))).transposed().to_4x4();m.translation=points[i]
    new[name]=m
groups={g.index:g.name for g in mesh.vertex_groups}
weights=[[(groups[g.group],g.weight) for g in v.groups if g.weight>1e-8] for v in mesh.data.vertices]
old_keys=[[v.co.copy() for v in key.data] for key in mesh.data.shape_keys.key_blocks]
def fit(point,assignments):
    p=mesh.matrix_world@point;result=Vector()
    for name,weight in assignments:
        if name==names[-1]:q=p+shift
        else:
            local=old[name].inverted()@p
            # The small tip through the hand stays anchored; free tail grows.
            local.x*=1. if name==names[0] and local.x<0 else 2.5
            local.y*=1.4;local.z*=1.4;q=new[name]@local
        result+=q*weight
    return mesh.matrix_world.inverted()@result
for key,coords in zip(mesh.data.shape_keys.key_blocks,old_keys):
    for i,point in enumerate(coords):key.data[i].co=fit(point,weights[i])
for vertex,point in zip(mesh.data.vertices,mesh.data.shape_keys.key_blocks[0].data):vertex.co=point.co
mesh.data.update()
probes={p['name']:rig.matrix_world@rig.data.bones[p['name']].matrix_local for p in config['body_probes']}
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for name,matrix in new.items():rig.data.edit_bones[name].matrix=rig.matrix_world.inverted()@matrix
for name,matrix in probes.items():
    matrix.translation+=shift;rig.data.edit_bones[name].matrix=rig.matrix_world.inverted()@matrix
bpy.ops.object.mode_set(mode='OBJECT')
native=Matrix.Rotation(math.pi/2,4,'Z')
def transform(name):
    m=native@rig.matrix_world@rig.data.bones[name].matrix_local;q=m.to_quaternion()
    return [v*39.37007874 for v in m.translation]+list(q)[1:]+[q.w]
config['native_transforms']=[transform(n) for n in names]
for p in config['body_probes']:p['native_transform']=transform(p['name'])
for guard in config['body_guards']:
    center=Vector(guard['rest_center'])+shift;guard['rest_center']=list(center)
    guard['native_transform'][:3]=[v*39.37007874 for v in native@center]
for bound in config['body_swept_bounds']:config['body_swept_bounds'][bound]=list(Vector(config['body_swept_bounds'][bound])+shift)
config.update(tail_segment_lengths_m=[(b-a).length for a,b in zip(points,points[1:])],tail_user_length_factor=2.5,tail_user_width_factor=1.4,
    tail_length_factor=config['tail_length_factor']*2.5,tail_width_factor=config['tail_width_factor']*1.4,
    body_center=list(Vector(config['body_center'])+shift),body_trail_shift_m=list(shift),tail_grip_tip_length_preserved=True)
config['tail_collision_radii_m']=[v*1.4 for v in config['tail_collision_radii_m']]
(ROOT/'config/runtime_dragon_drag.json').write_text(json.dumps(config,indent=2))
rig.data.pose_position='POSE';idle=bpy.data.actions['Invoker_Idle_Claw_Orbs'];rig.animation_data_create();rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0]
bpy.context.scene.frame_set(0)
runpy.run_path(str(ROOT/'scripts/stabilize_dragon_tail.py'))
print('LONG TAIL',length,'m; girth 1.4x; body size retained; rearward spacing',list(shift),flush=True)
