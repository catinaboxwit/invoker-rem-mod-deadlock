"""Half-length tail, planted standing/contact feet, and empty right claw."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];scene=bpy.context.scene
rig=bpy.data.objects['Rem_Rig'];dragon=bpy.data.objects['Forged_Dragon_Pillow'];body=bpy.data.objects['Invoker_Body']
path=ROOT/'config/runtime_dragon_drag.json';c=json.loads(path.read_text())
history=ROOT/'config/history/runtime_dragon_drag_v5.json'
if not history.exists():history.write_text(json.dumps(c,indent=2))
c=json.loads(history.read_text())
rig.animation_data_clear();rig.data.pose_position='REST'
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
world=rig.matrix_world.copy();inverse=world.inverted()
old={n:world@rig.data.bones[n].matrix_local for n in c['bones']};grip=old[c['bones'][0]].translation
delta_body=(old[c['bones'][-1]].translation-grip)*-.5
meta=json.loads((ROOT/'reports/dragon_tail_v5_weights.json').read_text())
shifts=[delta_body.copy() for v in dragon.data.vertices]
for i in meta['tail_vertices']:shifts[i]=Vector()
for r,ids in enumerate(meta['rings']):
    s=r/(len(meta['rings'])-1)*4;j=min(3,int(s));t=s-j
    center=old[c['bones'][j]].translation.lerp(old[c['bones'][j+1]].translation,t)
    shift=(grip+(center-grip)*.5)-center
    for i in ids:shifts[i]=shift
for key in dragon.data.shape_keys.key_blocks:
    for p,shift in zip(key.data,shifts):p.co+=dragon.matrix_world.inverted().to_3x3()@shift
for v,p in zip(dragon.data.vertices,dragon.data.shape_keys.key_blocks[0].data):v.co=p.co
dragon.data.update()
moving=c['bones']+c['skin_bones']+[h['name'] for h in c['twist_helpers']]
matrices={n:world@rig.data.bones[n].matrix_local for n in moving}
probes={p['name']:world@rig.data.bones[p['name']].matrix_local for p in c['body_probes']}
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for name,m in matrices.items():
    m.translation=grip+(m.translation-grip)*.5;rig.data.edit_bones[name].matrix=inverse@m
for name,m in probes.items():m.translation+=delta_body;rig.data.edit_bones[name].matrix=inverse@m
bpy.ops.object.mode_set(mode='OBJECT')
native=Matrix.Rotation(math.pi/2,4,'Z')
def transform(name):
    m=native@world@rig.data.bones[name].matrix_local;q=m.to_quaternion()
    return [v*39.37007874 for v in m.translation]+list(q)[1:]+[q.w]
c['native_transforms']=[transform(n) for n in c['bones']]
for p in c['body_probes']:p['native_transform']=transform(p['name'])
for g in c['body_guards']:
    p=Vector(g['rest_center'])+delta_body;g['rest_center']=list(p);g['native_transform'][:3]=[v*39.37007874 for v in native@p]
for key in c['body_swept_bounds']:c['body_swept_bounds'][key]=list(Vector(c['body_swept_bounds'][key])+delta_body)
c['body_center']=list(Vector(c['body_center'])+delta_body);c['tail_segment_lengths_m']=[v*.5 for v in c['tail_segment_lengths_m']]
c['tail_v6_length_factor']=.5;c['tail_length_factor']*=.5;c['tail_user_length_factor']*=.5
path.write_text(json.dumps(c,indent=2))

# Source animation, not a permanent foot mask: planted phases receive IK,
# while swing phases and jump clips retain their own motion.
rig.data.pose_position='POSE';rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
foot_ids={}
for side in ('L','R'):
    selected={g.index for g in body.vertex_groups if g.name in ('ankle_'+side,'ball_'+side,'ball_end_'+side)}
    foot_ids[side]=[v.index for v in body.data.vertices if sum(a.weight for a in v.groups if a.group in selected)>.95]
    assert len(foot_ids[side])>20
def evaluate():
    bpy.context.view_layer.update();obj=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=obj.to_mesh()
    values={s:[obj.matrix_world@m.vertices[i].co for i in ids] for s,ids in foot_ids.items()};obj.to_mesh_clear();return values
def activate(action,frame):
    rig.animation_data_clear()
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    scene.frame_set(frame);bpy.context.view_layer.update()
def set_world(name,matrix):rig.pose.bones[name].matrix=inverse@matrix;bpy.context.view_layer.update()
def planted_target(side,points):
    ankle=world@rig.pose.bones['ankle_'+side].matrix;front=world@rig.pose.bones['ball_end_'+side].matrix.translation
    forward=front-ankle.translation;forward.z=0;forward.normalize()
    span=max(.08,(front-ankle.translation).length)
    ordered=sorted(points,key=lambda p:(p-ankle.translation).dot(forward));n=max(4,len(points)//3)
    heel=ordered[:n];toe=ordered[-n:]
    a=min(heel,key=lambda p:p.z);b=min(toe,key=lambda p:p.z);v=b-a;flat=v.copy();flat.z=0
    q=v.rotation_difference(flat) if v.length>1e-6 and flat.length>1e-6 else ankle.to_quaternion()@ankle.to_quaternion().inverted()
    rotated=[ankle.translation+q@(p-ankle.translation) for p in points]
    desired=(q@ankle.to_quaternion()).to_matrix().to_4x4();desired.translation=ankle.translation.copy();desired.translation.z-=min(p.z for p in rotated)
    return desired
def solve_leg(side,target):
    a,b,e=['leg_upper_'+side,'leg_lower_'+side,'ankle_'+side]
    hip=world@rig.pose.bones[a].matrix;knee=world@rig.pose.bones[b].matrix;ankle=world@rig.pose.bones[e].matrix
    p,q,r=hip.translation,knee.translation,ankle.translation;length0=(q-p).length;length1=(r-q).length
    delta=target.translation-p;distance=min(length0+length1-1e-6,max(abs(length0-length1)+1e-6,delta.length));direction=delta.normalized()
    bend=q-p;bend=(bend-direction*bend.dot(direction)).normalized()
    along=(length0*length0-length1*length1+distance*distance)/(2*distance);height=math.sqrt(max(0,length0*length0-along*along))
    new_knee=p+direction*along+bend*height
    rotate=(q-p).rotation_difference(new_knee-p);m=(rotate@hip.to_quaternion()).to_matrix().to_4x4();m.translation=p;set_world(a,m)
    lower=world@rig.pose.bones[b].matrix;end=world@rig.pose.bones[e].matrix
    rotate=(end.translation-lower.translation).rotation_difference(target.translation-lower.translation)
    m=(rotate@lower.to_quaternion()).to_matrix().to_4x4();m.translation=lower.translation;set_world(b,m)
    m=target.copy();m.translation=world@rig.pose.bones[e].head;set_world(e,m)
names=['Invoker_Idle_Claw_Orbs']+[f'Invoker_Run_{i:02}' for i in range(1,7)]+[f'Invoker_Ranged_{i:02}' for i in range(1,8)]+['Rem_Cast_Stand','Rem_Cast_SackToss']
report=[]
for name in names:
    action=bpy.data.actions[name];first,last=map(round,action.frame_range);running=name.startswith('Invoker_Run_')
    minima={s:float('inf') for s in ('L','R')}
    if running:
        for f in range(first,last+1):
            activate(action,f);pts=evaluate()
            for s in minima:minima[s]=min(minima[s],min(p.z for p in pts[s]))
    count=0;lowest=1e6;highest=0
    for f in range(first,last+1):
        activate(action,f);pts=evaluate();targets={s:planted_target(s,pts[s]) for s in ('L','R') if not running or min(p.z for p in pts[s])<minima[s]+.035}
        if not targets:continue
        lower=0.
        for s,target in targets.items():
            hip=(world@rig.pose.bones['leg_upper_'+s].matrix).translation;knee=world@rig.pose.bones['leg_lower_'+s].head;ankle=world@rig.pose.bones['ankle_'+s].head
            length=(knee-hip).length+(ankle-knee).length-.001;horizontal=Vector((target.translation.x-hip.x,target.translation.y-hip.y,0)).length
            max_hip=target.translation.z+math.sqrt(max(.0001,length*length-horizontal*horizontal));lower=max(lower,hip.z-max_hip)
        if lower>0:
            pelvis=world@rig.pose.bones['pelvis'].matrix;pelvis.translation.z-=lower;set_world('pelvis',pelvis)
        for s,target in targets.items():solve_leg(s,target)
        checked=evaluate()
        for s in targets:
            z=min(p.z for p in checked[s]);lowest=min(lowest,z);highest=max(highest,abs(z));count+=1
        changed=['pelvis']+[b+'_'+s for s in targets for b in ('leg_upper','leg_lower','ankle')]
        for n in changed:
            p=rig.pose.bones[n];p.rotation_mode='QUATERNION'
            for attr in ('location','rotation_quaternion','scale'):p.keyframe_insert(attr,frame=f,group=n)
    report.append({'action':name,'contact_samples':count,'lowest_sole_m':lowest,'max_contact_height_error_m':highest})
    print('FEET GROUNDED',name,count,'contacts; max error',highest,flush=True)
(ROOT/'reports/v6_foot_plant.json').write_text(json.dumps(report,indent=2))

# Preserve these meshes as a reusable source for Lil Helper, not the hero.
collection=bpy.data.collections.new('Lil Helper orb sources');scene.collection.children.link(collection)
for name in ('Runtime_Orb_Quas','Runtime_Orb_Wex','Runtime_Orb_Exort'):
    obj=bpy.data.objects[name];bpy.data.collections['Invoker on Rem'].objects.unlink(obj);collection.objects.link(obj);obj.hide_render=True
activate(bpy.data.actions['Invoker_Idle_Claw_Orbs'],0)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v6.blend'))
print('V6 READY; tail main length',sum(c['tail_segment_lengths_m']),flush=True)
