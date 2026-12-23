"""Persona idle/claw baseline, a neck extension cap, and animated orb props.

Run on assets/rigged/invoker_rem_dragon.blend with Blender's isolated profile.
"""
import json
import math
import runpy
import statistics
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
ASSETS = ROOT / 'assets'
REPORTS = ROOT / 'reports'
OUT = ASSETS / 'rigged'
scene = bpy.context.scene
scene.render.fps = 30
rig = bpy.data.objects['Rem_Rig']
rig.animation_data_clear()
for p in rig.pose.bones:
    p.matrix_basis = Matrix.Identity(4)
rig_world = rig.matrix_world.copy()
rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
signature = [(b.name, b.parent.name if b.parent else None, [v for row in b.matrix_local for v in row]) for b in rig.data.bones]
bpy.context.view_layer.update()


def imported(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objects = list(set(bpy.data.objects)-before)
    arm = next(o for o in objects if o.type == 'ARMATURE')
    meshes = [o for o in objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == arm for m in o.modifiers)]
    actions = {}
    if arm.animation_data:
        for t in arm.animation_data.nla_tracks:
            for s in t.strips:
                actions[s.action.name] = (s.action, s.action_slot)
    arm.animation_data_clear()
    return arm, meshes, objects, actions


def play(arm, binding, frame):
    arm.animation_data_create()
    arm.animation_data.action, arm.animation_data.action_slot = binding
    whole = math.floor(frame)
    scene.frame_set(whole, subframe=frame-whole)
    bpy.context.view_layer.update()


def reset(arm):
    arm.animation_data_clear()
    for p in arm.pose.bones:
        p.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def basis_for(name, pose):
    b = rig.data.bones[name]
    return b.convert_local_to_pose(pose[name], rest[name],
        parent_matrix=pose[b.parent.name] if b.parent else Matrix.Identity(4),
        parent_matrix_local=rest[b.parent.name] if b.parent else Matrix.Identity(4), invert=True)


def set_matrix(name, matrix):
    p = rig.pose.bones[name]
    p.matrix = matrix
    bpy.context.view_layer.update()


def key_pose(names, frame):
    for name in names:
        p = rig.pose.bones[name]
        p.rotation_mode = 'QUATERNION'
        for prop in ('location','rotation_quaternion','scale'):
            p.keyframe_insert(prop, frame=frame, group=name)


# Use the original weapon mesh as the size reference, not a guessed orb size.
candle = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('.weapon'))
candle_points = [candle.matrix_world@v.co for v in candle.data.vertices]
candle_dims = Vector([max(p[i] for p in candle_points)-min(p[i] for p in candle_points) for i in range(3)])

existing = {}
for a in bpy.data.actions:
    if a.name.startswith(('Invoker_Run_','Invoker_Ranged_','models/heroes_wip/familiar/clips/')) and a.slots:
        existing[a.name] = (a,a.slots[0])

# Retain the already-reviewed left hand carry pose from the new run library.
carry_action = existing['Invoker_Run_01']
play(rig,carry_action,carry_action[0].frame_range[0])
carry_names = {n for n in rest if n in ('clavicle_L','arm_upper_L','arm_lower_L','hand_L','attachHand_L')
               or (n.startswith('finger_') and n.endswith('_L')) or n.startswith('pillow_')}
carry = {n:rig.pose.bones[n].matrix_basis.copy() for n in carry_names}
reset(rig)

source,_,source_objects,source_actions = imported(ASSETS/'invoker_persona/idle_reference/invoker_idle.gltf')
source_binding = source_actions['idle_anim']
source_rest = {b.name:(source.matrix_world@b.matrix_local).copy() for b in source.data.bones}
common = set(source_rest)&set(rest)
right_names = {n for n in common if n in ('clavicle_R','arm_upper_R','arm_lower_R','hand_R') or (n.startswith('finger_') and n.endswith('_R'))}
source_first,source_last = [round(v) for v in source_binding[0].frame_range]
period = source_last-source_first
neck_samples = []
for f in range(source_first,source_last+1,5):
    play(source,source_binding,f)
    h=source.matrix_world@source.pose.bones['head'].head
    n=source.matrix_world@source.pose.bones['neck_0'].head
    neck_samples.append(h.z-n.z)
neck_cap = statistics.median(neck_samples)*0.44


def idle_source(frame):
    play(source,source_binding,source_first+(frame%period))


def desired_rotation(name):
    delta=(source.matrix_world@source.pose.bones[name].matrix).to_quaternion()@source_rest[name].to_quaternion().inverted()
    return rig_world.to_quaternion().inverted()@delta@(rig_world@rest[name]).to_quaternion()


def cap_neck():
    head=rig_world@rig.pose.bones['head'].head
    neck=rig_world@rig.pose.bones['neck_0'].head
    excess=max(0.0,head.z-neck.z-neck_cap)
    if excess:
        world=rig_world@rig.pose.bones['head'].matrix
        world.translation.z-=excess
        set_matrix('head',rig_world.inverted()@world)
    return excess


def ground_drag(pose):
    grip_rest=rig_world@rest['pillow_0'].translation
    grip_now=rig_world@pose['pillow_0'].translation
    body_deform=Matrix.Translation(Vector((grip_now.x-grip_rest.x,grip_now.y-grip_rest.y,0)))
    grip_deform=rig_world@pose['pillow_0']@(rig_world@rest['pillow_0']).inverted()
    for name,t in [('pillow_1',1/3),('pillow_s_0',2/3),('pillow_s_1',1)]:
        wr=rig_world@rest[name]
        rotation=grip_deform.to_quaternion().slerp(Matrix.Identity(4).to_quaternion(),t)@wr.to_quaternion()
        desired=rotation.to_matrix().to_4x4()
        desired.translation=(grip_deform@wr.translation).lerp(body_deform@wr.translation,t)
        pose[name]=rig_world.inverted()@desired


# The long display loop repeats the body idle twice, while orb props transition
# slowly between two of their original animation sequences.
display_last=period*2
reset(rig)
default=bpy.data.actions.new('Invoker_Idle_Claw_Orbs')
default.use_fake_user=True
rig.animation_data_create()
rig.animation_data.action=default
idle_keys=common|carry_names
for frame in range(display_last+1):
    idle_source(frame)
    pose={}
    for b in rig.data.bones:
        name=b.name
        parent=b.parent
        inherited=pose[parent.name]@rest[parent.name].inverted()@rest[name] if parent else rest[name].copy()
        if name in carry:
            desired=b.convert_local_to_pose(carry[name],rest[name],
                parent_matrix=pose[parent.name] if parent else Matrix.Identity(4),
                parent_matrix_local=rest[parent.name] if parent else Matrix.Identity(4))
        elif name in common:
            desired=desired_rotation(name).to_matrix().to_4x4()
            desired.translation=inherited.translation
            if name=='pelvis':
                displacement=(source.matrix_world@source.pose.bones[name].head)-source_rest[name].translation
                desired.translation+=rig_world.inverted().to_3x3()@(displacement*.44)
        else:
            desired=inherited
        pose[name]=desired
    ground_drag(pose)
    for name in idle_keys:
        rig.pose.bones[name].rotation_mode='QUATERNION'
        rig.pose.bones[name].matrix_basis=basis_for(name,pose)
    bpy.context.view_layer.update()
    cap_neck()
    key_pose(idle_keys,frame)
default_binding=(default,rig.animation_data.action_slot)
print('BAKED DEFAULT IDLE',display_last,'frames; NECK CAP',neck_cap,flush=True)

# Locomotion now uses the idle's claw arm. Firing gestures and Rem's melee arm
# motion are preserved, while the neck cap is baked into every available clip.
cap_stats=[]
for name,binding in existing.items():
    reset(rig)
    rig.animation_data_create()
    rig.animation_data.action,rig.animation_data.action_slot=binding
    first,last=[round(v) for v in binding[0].frame_range]
    override_right=name.startswith('Invoker_Run_') or name.endswith(('/aim_idle','/weapon_run_n'))
    adjustments=[]
    for frame in range(first,last+1):
        if override_right:
            idle_source(frame)
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        if override_right:
            pose={n:rig.pose.bones[n].matrix.copy() for n in rest}
            for b in rig.data.bones:
                n=b.name
                if n not in right_names:
                    continue
                inherited=pose[b.parent.name]@rest[b.parent.name].inverted()@rest[n] if b.parent else rest[n]
                desired=desired_rotation(n).to_matrix().to_4x4()
                desired.translation=inherited.translation
                pose[n]=desired
                rig.pose.bones[n].matrix_basis=basis_for(n,pose)
            bpy.context.view_layer.update()
            key_pose(right_names,frame)
        adjustments.append(cap_neck())
        key_pose(['head'],frame)
    cap_stats.append({'action':name,'claw_arm_override':override_right,'max_head_lowering':max(adjustments)})
    print('UPDATED',name,flush=True)
reset(rig)
for o in source_objects:
    bpy.data.objects.remove(o,do_unlink=True)
for a,_ in source_actions.values():
    bpy.data.actions.remove(a)
play(rig,default_binding,0)

# The anchor follows the hand, while each attached prop keeps its original
# seven-bone skeleton and two original idle motions.
props=bpy.data.collections.new('Quas Wex Exort - animated candle replacement')
scene.collection.children.link(props)
palm=(rig_world@rig.pose.bones['hand_R'].head+rig_world@rig.pose.bones['finger_middle_0_R'].head)*.5
anchor=bpy.data.objects.new('Orb_Claw_Anchor',None)
props.objects.link(anchor)
desired_anchor=Matrix.Translation(palm+Vector((0,0,.085)))
anchor.parent=rig
anchor.parent_type='BONE'
anchor.parent_bone='hand_R'
bpy.context.view_layer.update()
anchor.matrix_world=desired_anchor

orb_bindings=[]
orb_reports=[]
radius=min(candle_dims.x,candle_dims.y)*.22
diameter=min(candle_dims.x,candle_dims.y,candle_dims.z)*.34
for index,orb in enumerate(('quas','wex','exort')):
    arm,meshes,objects,original_actions=imported(ASSETS/f'invoker_persona/orbs/{orb}/{orb}.gltf')
    arm.name='Orb_'+orb.title()+'_Rig'
    selected=list(original_actions.values())
    caches=[]
    all_points=[]
    for action,slot in selected:
        first,last=[round(v) for v in action.frame_range]
        cache=[]
        for f in range(first,last+1):
            play(arm,(action,slot),f)
            # Loadout clips place the orb several metres around Invoker's
            # original model. Localize that travel to the new hand cluster.
            for p in arm.pose.bones:
                if p.parent is None:
                    p.location=(0,0,0)
            bpy.context.view_layer.update()
            cache.append({p.name:p.matrix_basis.copy() for p in arm.pose.bones})
            if f==first or f==last or (f-first)%max(1,(last-first)//12)==0:
                depsgraph=bpy.context.evaluated_depsgraph_get()
                for mesh in meshes:
                    obj=mesh.evaluated_get(depsgraph)
                    temp=obj.to_mesh()
                    all_points.extend(obj.matrix_world@v.co for v in temp.vertices)
                    obj.to_mesh_clear()
        caches.append(cache)
    reset(arm)
    low=Vector([min(p[i] for p in all_points) for i in range(3)])
    high=Vector([max(p[i] for p in all_points) for i in range(3)])
    center=(low+high)/2
    scale=diameter/max(high-low)
    motion=bpy.data.actions.new('Orb_'+orb.title()+'_Slow_Base_Idles')
    motion.use_fake_user=True
    arm.animation_data_create()
    arm.animation_data.action=motion
    for frame in range(display_last+1):
        # Blend toward the other original clip over each half of the loop.
        blend=.5-.5*math.cos(2*math.pi*frame/display_last)
        sampled=[]
        for cache in caches:
            cycles=max(1,round(display_last*.30/(len(cache)-1)))
            time=(frame/display_last*cycles*(len(cache)-1))%(len(cache)-1)
            i=math.floor(time)
            sampled.append({n:cache[i][n].lerp(cache[i+1][n],time-i) for n in cache[i]})
        for p in arm.pose.bones:
            p.rotation_mode='QUATERNION'
            p.matrix_basis=sampled[0][p.name].lerp(sampled[1][p.name],blend)
            for prop in ('location','rotation_quaternion','scale'):
                p.keyframe_insert(prop,frame=frame,group=p.name)
    binding=(motion,arm.animation_data.action_slot)
    orb_bindings.append((arm,binding))
    holder=bpy.data.objects.new('Orb_'+orb.title()+'_Orbit',None)
    props.objects.link(holder)
    holder.parent=anchor
    arm_world=arm.matrix_world.copy()
    arm.parent=holder
    arm.matrix_parent_inverse=Matrix.Identity(4)
    arm.matrix_basis=Matrix.Scale(scale,4)@Matrix.Translation(-center)@arm_world
    for o in objects:
        if o==arm or o in meshes:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            props.objects.link(o)
        else:
            bpy.data.objects.remove(o,do_unlink=True)
    for frame in range(display_last+1):
        phase=2*math.pi*(frame/display_last+index/3)
        holder.location=(radius*math.cos(phase),radius*math.sin(phase),.009*math.sin(phase*2))
        holder.keyframe_insert('location',frame=frame)
    holder.animation_data.action.name='Orb_'+orb.title()+'_Slow_Orbit'
    for a,_ in original_actions.values():
        bpy.data.actions.remove(a)
    orb_reports.append({'orb':orb,'bones':len(arm.data.bones),'scale':scale,'max_model_diameter':diameter,
                        'source_clips':[a for a in original_actions], 'requested_playback_rate':.30,
                        'root_travel_removed':True,
                        'actual_playback_rates':[max(1,round(display_last*.30/(len(c)-1)))*(len(c)-1)/display_last for c in caches]})
    print('BUILT ORB',orb,scale,flush=True)

play(rig,default_binding,0)
from orb_layout import arrange
layout=arrange(list(candle_dims),display_last)
from orb_clearance import secure
clearance=secure()
layout['hand_clearance']=clearance
for entry in orb_reports:
    entry['scale']*=.25/.34
    entry['max_model_diameter']=layout['orb_diameter']
for arm,binding in orb_bindings:
    arm.animation_data.action,arm.animation_data.action_slot=binding
scene.frame_start=0
scene.frame_end=display_last
scene.frame_set(0)
bpy.context.view_layer.update()

preview=OUT/'previews'
cam=bpy.data.objects['Review camera']
cam.data.ortho_scale=1.95
cam.location=(2.6,-4,1.6)
cam.rotation_euler=(Vector((0,.12,.70))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=1100
scene.render.resolution_y=1100
scene.cycles.samples=32
scene.render.filepath=str(preview/'idle_claw_orbs.png')
bpy.ops.render.render(write_still=True)
cam.data.ortho_scale=.72
cam.location=palm+Vector((.8,-2,.55))
cam.rotation_euler=(palm+Vector((0,0,.06))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(preview/'claw_orbs_closeup.png')
bpy.ops.render.render(write_still=True)

# Verify the neck cap and the whole animated orb cluster's occupied bounds.
checks=[]
for frame in range(0,display_last+1,29):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    h=rig_world@rig.pose.bones['head'].head
    n=rig_world@rig.pose.bones['neck_0'].head
    points=[]
    depsgraph=bpy.context.evaluated_depsgraph_get()
    for mesh in [o for o in props.objects if o.type=='MESH']:
        obj=mesh.evaluated_get(depsgraph)
        data=obj.to_mesh()
        points.extend(anchor.matrix_world.inverted()@obj.matrix_world@v.co for v in data.vertices)
        obj.to_mesh_clear()
    dims=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
    assert h.z-n.z<=neck_cap+1e-4,(frame,h.z-n.z,neck_cap)
    assert all(dims[i]<=candle_dims[i]+.001 for i in range(3)),(frame,dims,list(candle_dims))
    checks.append({'frame':frame,'neck_vertical':h.z-n.z,'orb_cluster_dimensions':dims})
assert signature==[(b.name,b.parent.name if b.parent else None,[v for row in b.matrix_local for v in row]) for b in rig.data.bones]
scene.frame_set(0)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
for c in (bpy.data.collections['Invoker on Rem'],props):
    for o in c.objects:
        o.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(OUT/'invoker_rem_orbs_idle.glb'),export_format='GLB',use_selection=True,
    export_skins=True,export_animations=True,export_animation_mode='ACTIVE_ACTIONS',export_force_sampling=True,
    export_morph_animation=False)
cam.location=(2.6,-4,1.6)
cam.data.ortho_scale=1.95
cam.rotation_euler=(Vector((0,.12,.70))-cam.location).to_track_quat('-Z','Y').to_euler()
runpy.run_path(str(ROOT/'scripts/prepare_review_scene.py'))['prepare']()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'invoker_rem_orbs.blend'))
report={'source_idle':'idle_anim','idle_display_frames':display_last,'fps':30,'neck_reference_scale':.44,
        'source_idle_neck_vertical_median':statistics.median(neck_samples),'neck_vertical_cap':neck_cap,
        'rem_original_neck_vertical':(rig_world@rest['head'].translation).z-(rig_world@rest['neck_0'].translation).z,
        'rem_skeleton_unchanged':True,'rem_bones':len(rest),'claw_pose_bones':sorted(right_names),
        'updated_body_actions':cap_stats,'candle_reference_dimensions':list(candle_dims),'orbs':orb_reports,'orb_layout':layout,
        'sampled_checks':checks,'limitations':['Orb props keep separate seven-bone rigs; in-game animated attachment/particle hookup is pending.',
          'Neck cap and claw pose are baked in prototype animation tracks; Rem bind skeleton stays unchanged.',
          'Existing casting gestures and Rem melee arm motion are preserved as overrides.']}
(REPORTS/'idle_orbs_neck.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('IDLE ORBS NECK COMPLETE',neck_cap,'meters',flush=True)
