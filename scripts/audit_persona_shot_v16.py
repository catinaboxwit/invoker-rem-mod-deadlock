"""Compare compiled firing overlays, including composition over stock idle/run poses."""
import bpy,json,math,struct
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1];scene=bpy.context.scene;scene.render.fps=30;scene.render.fps_base=1
def load(stem):
    for obj in list(scene.objects):bpy.data.objects.remove(obj,do_unlink=True)
    for a in list(bpy.data.actions):bpy.data.actions.remove(a)
    p=ROOT/f'assets/compiled_review/{stem}.gltf';d=json.loads(p.read_text())
    buffers=[bytearray((p.parent/b['uri']).read_bytes()) for b in d['buffers']]
    for animation in d.get('animations',[]):
        animation['name']=animation['name'].replace('\\','/').split('/')[-1]
        for c in animation['channels']:
            if c['target']['path']!='rotation':continue
            acc=d['accessors'][animation['samplers'][c['sampler']]['output']]
            view=d['bufferViews'][acc['bufferView']];data=buffers[view['buffer']]
            start=view.get('byteOffset',0)+acc.get('byteOffset',0);stride=view.get('byteStride',16);previous=None
            for i in range(acc['count']):
                offset=start+i*stride;q=struct.unpack_from('<4f',data,offset)
                if previous and sum(x*y for x,y in zip(previous,q))<0:q=tuple(-v for v in q);struct.pack_into('<4f',data,offset,*q)
                previous=q
    for i,data in enumerate(buffers):
        name=f'{stem}_shot_audit_{i}.bin';(p.parent/name).write_bytes(data);d['buffers'][i]['uri']=name
    short=p.with_name(stem+'_shot_audit.gltf');short.write_text(json.dumps(d));bpy.ops.import_scene.gltf(filepath=str(short))
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    for o in scene.objects:
        if o.type=='MESH':o.hide_viewport=True
    actions={s.action.name:(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips}
    return rig,actions
def sample(rig,binding):
    rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action,rig.animation_data.action_slot=binding
    first,last=binding[0].frame_range;out=[]
    assert last-first>=14.99,(binding[0].name,first,last)
    for i in range(16):
        scene.frame_set(round(first+i));bpy.context.view_layer.update()
        out.append({b.name:b.matrix_basis.decompose() for b in rig.pose.bones})
    return out
rig,actions=load('v16_stock_shoot');stock=sample(rig,actions['shoot_idle'])
rig,actions=load('v16_persona_shot');candidate=sample(rig,actions['shoot_idle'])
bases={n:sample(rig,actions[n]) for n in ('weapon_stand_idle','weapon_run_n')}
authored=json.loads((ROOT/'reports/v16_shot_authoring.json').read_text())
gesture=set(authored['gesture_bones']);allowed=gesture|{'weaponPivot','weapon','weaponHand_R'}
def angle(a,b):return 2*math.acos(min(1.,abs(a.normalized().dot(b.normalized()))))
outside={'rotation_radians':0.,'translation_m':0.,'scale':0.}
outside_translation={}
for a,b in zip(stock,candidate):
    for name in a.keys()&b.keys()-allowed:
        l,q,s=a[name];L,Q,S=b[name]
        outside['rotation_radians']=max(outside['rotation_radians'],angle(q,Q))
        outside['translation_m']=max(outside['translation_m'],(l-L).length)
        outside_translation[name]=max(outside_translation.get(name,0.),(l-L).length)
        outside['scale']=max(outside['scale'],max(abs(x-y) for x,y in zip(s,S)))
assert outside['rotation_radians']<.01 and outside['translation_m']<.001 and outside['scale']<.001,(outside,sorted(outside_translation.items(),key=lambda x:-x[1])[:12])
peak={n:max(angle(a[n][1],b[n][1]) for a,b in zip(stock,candidate)) for n in ('arm_upper_R','arm_lower_R','hand_R')}
assert max(peak.values())>math.radians(5),peak
boundary=max(angle(stock[i][n][1],candidate[i][n][1]) for i in (0,15) for n in gesture)
assert boundary<.01,boundary
def pose(values):
    rig.animation_data_clear()
    for p in rig.pose.bones:
        p.matrix_basis=Matrix.Identity(4)
        if p.name in values:
            l,q,s=values[p.name];p.rotation_mode='QUATERNION';p.location=l;p.rotation_quaternion=q;p.scale=s
    bpy.context.view_layer.update()
    pivot=rig.pose.bones['weaponPivot'].matrix.copy();pivot.translation=rig.pose.bones['spine_3'].matrix.translation
    rig.pose.bones['weaponPivot'].matrix=pivot;bpy.context.view_layer.update()
    rig.pose.bones['weapon'].matrix=rig.pose.bones['attachHand_R'].matrix.copy();bpy.context.view_layer.update()
    goals={n:(rig.pose.bones[g].matrix.translation-rig.pose.bones[n].matrix.translation).length for n,g in [('hand_R','weaponHand_R'),('hand_L','weaponHand_L')]}
    feet={n:rig.pose.bones[n].matrix.copy() for n in ('ankle_L','ankle_R')}
    return goals,feet
def compose(base,delta):
    out={}
    for n,(l,q,s) in base.items():
        L,Q,S=delta[n];ref_l,ref_q,ref_s=stock[0][n]
        # glTF carries the additive over its sampling bind, which differs
        # from the render rig's local bind. Strip that frame-zero reference
        # before composing its motion over an existing base pose.
        out[n]=(l+L-ref_l,q@(ref_q.inverted()@Q),s+S-ref_s)
    return out
results=[]
for mode in ('bind','weapon_stand_idle','weapon_run_n'):
    increases={'hand_R':0.,'hand_L':0.};max_errors={'stock':{'hand_R':0.,'hand_L':0.},'candidate':{'hand_R':0.,'hand_L':0.}};foot_error=0.
    for i in range(16):
        old=stock[i] if mode=='bind' else compose(bases[mode][i],stock[i])
        new=candidate[i] if mode=='bind' else compose(bases[mode][i],candidate[i])
        a,fa=pose(old);b,fb=pose(new)
        for n in a:
            increases[n]=max(increases[n],b[n]-a[n]);max_errors['stock'][n]=max(max_errors['stock'][n],a[n]);max_errors['candidate'][n]=max(max_errors['candidate'][n],b[n])
        foot_error=max(foot_error,max((fa[n].translation-fb[n].translation).length for n in fa))
    assert max(increases.values())<.005,(mode,increases,max_errors)
    assert foot_error<.001,(mode,foot_error)
    results.append({'base_pose':mode,'maximum_goal_error_increase_m':increases,'absolute_goal_errors_m':max_errors,'foot_position_difference_m':foot_error})
report={'passed':True,'frames':16,'duration':.5,'non_gesture_local_pose_difference':outside,
        'peak_custom_rotation_degrees':{n:math.degrees(v) for n,v in peak.items()},
        'start_end_difference_degrees':math.degrees(boundary),'composition_checks':results,
        'compiled_pose_and_follow_bone_checks_only':True,'game_graph_executed':False,'physics_executed':False,
        'review_quaternion_signs_normalized_for_shortest_arc':True}
(ROOT/'reports/v16_compiled_shot_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
