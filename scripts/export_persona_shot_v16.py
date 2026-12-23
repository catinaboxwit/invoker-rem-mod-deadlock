"""Blend one Persona right-arm gesture into stock recoil, then bake its actual hand targets."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Quaternion
ROOT=Path(__file__).resolve().parents[1];plan=json.loads((ROOT/'config/runtime_v16_plan.json').read_text())
scene=bpy.context.scene;scene.render.fps=30;scene.render.fps_base=1
rig=bpy.data.objects['Rem_Rig'];rig_world=rig.matrix_world.copy();rig.data.pose_position='POSE'
rig.hide_set(False);rig.hide_viewport=False
for obj in scene.objects:
    if obj.type=='MESH':obj.hide_viewport=True
def reset(obj):
    obj.animation_data_clear()
    for b in obj.pose.bones:b.matrix_basis=Matrix.Identity(4)
def sample(obj,action,slot,frames):
    reset(obj);obj.animation_data_create();obj.animation_data.action=action;obj.animation_data.action_slot=slot
    first,last=action.frame_range;poses=[]
    for i in range(frames):
        f=first+i # native 30 Hz, no whole-sequence compression
        assert f<=last+.01,(action.name,f,last)
        scene.frame_set(math.floor(f),subframe=f-math.floor(f));bpy.context.view_layer.update()
        poses.append({b.name:b.matrix_basis.decompose() for b in obj.pose.bones})
    return poses
persona=bpy.data.actions[plan['source_action']]
custom=sample(rig,persona,persona.slots[0],16)
source_span={n:max(math.degrees(custom[0][n][1].rotation_difference(p[n][1]).angle) for p in custom) for n in ('arm_upper_R','arm_lower_R','hand_R')}
assert max(source_span.values())>5,('Persona source did not evaluate',source_span,persona.frame_range[:])
reset(rig)
doc=json.loads((ROOT/'assets/compiled_review/v16_stock_shoot.gltf').read_text())
for a in doc.get('animations',[]):a['name']=a['name'].replace('\\','/').split('/')[-1]
short=ROOT/'assets/compiled_review/v16_stock_shoot_short.gltf';short.write_text(json.dumps(doc))
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(short))
objects=set(bpy.data.objects)-before;stock_rig=next(o for o in objects if o.type=='ARMATURE')
binding=next((s.action,s.action_slot) for t in stock_rig.animation_data.nla_tracks for s in t.strips if s.action.name.startswith('shoot_idle'))
stock=sample(stock_rig,*binding,16)
reset(stock_rig)
for obj in objects:
    if obj.type=='MESH':obj.hide_viewport=True
gesture={'clavicle_R','arm_upper_R','arm_lower_R','hand_R'}|{b.name for b in rig.pose.bones if b.name.startswith('finger_') and b.name.endswith('_R')}
identity=Quaternion();poses=[];errors=[]
for i in range(16):
    reset(rig)
    for name,(l,q,s) in stock[i].items():
        if name not in rig.pose.bones:continue
        p=rig.pose.bones[name];p.rotation_mode='QUATERNION';p.location=l;p.rotation_quaternion=q;p.scale=s
    t=i/15
    def smooth(x):x=max(0.,min(1.,x));return x*x*(3-2*x)
    envelope=smooth(t/.15)*(1-smooth((t-.65)/.35))
    for name in gesture:
        base=custom[0][name][1];now=custom[i][name][1]
        delta=base.inverted()@now
        rig.pose.bones[name].rotation_quaternion=stock[i][name][1]@identity.slerp(delta,plan['overlay_strength']*envelope)
    bpy.context.view_layer.update()
    # Preserve the two stock pre-IK FollowBone relationships and bake the
    # right target. The left target is rooted independently and stays stock.
    pivot=rig.pose.bones['weaponPivot'].matrix.copy();pivot.translation=rig.pose.bones['spine_3'].matrix.translation
    rig.pose.bones['weaponPivot'].matrix=pivot;bpy.context.view_layer.update()
    rig.pose.bones['weapon'].matrix=rig.pose.bones['attachHand_R'].matrix.copy();bpy.context.view_layer.update()
    goals={'weaponHand_R':rig.pose.bones['hand_R'].matrix.copy()}
    for name,m in goals.items():rig.pose.bones[name].matrix=m
    bpy.context.view_layer.update()
    errors.append({'weaponHand_R':(rig.pose.bones['weaponHand_R'].matrix.translation-rig.pose.bones['hand_R'].matrix.translation).length})
    poses.append({b.name:b.matrix_basis.decompose() for b in rig.pose.bones})
composed_peak={n:max(math.degrees(stock[i][n][1].rotation_difference(poses[i][n][1]).angle) for i in range(16)) for n in ('arm_upper_R','arm_lower_R','hand_R')}
assert max(composed_peak.values())>5,('Gesture lost during composition',composed_peak)
reset(rig);action=bpy.data.actions.new('shoot_persona_overlay');action.use_fake_user=True
rig.animation_data_create();rig.animation_data.action=action;previous={}
for i,pose in enumerate(poses):
    for name,(l,q,s) in pose.items():
        p=rig.pose.bones[name];p.rotation_mode='QUATERNION';q=q.copy()
        if name in previous and previous[name].dot(q)<0:q.negate()
        previous[name]=q.copy();p.location=l;p.rotation_quaternion=q;p.scale=s
        for attr in ('location','rotation_quaternion'):p.keyframe_insert(attr,frame=i,group=name)
for curve in action.layers[0].strips[0].channelbag(action.slots[0]).fcurves:
    for key in curve.keyframe_points:key.interpolation='LINEAR'
scene.frame_start=0;scene.frame_end=15;scene.frame_set(0)
source_scene=ROOT/'assets/rigged/invoker_persona_shot_v16.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(source_scene))
sys.path.insert(0,str(ROOT/'tools/BlenderSource2Tools'))
import io_scene_valvesource2 as exporter
from io_scene_valvesource2 import utils
exporter.register()
rig.matrix_world=Matrix.Rotation(math.pi/2,4,'Z')@rig_world
scene.vs.export_path=str(Path(plan['content'])/'models/invoker_rem/v16')
scene.vs.export_format='DMX';scene.vs.dmx_encoding='9';scene.vs.dmx_format='22_modeldoc'
scene.vs.model_scale=39.37007874015748;scene.vs.up_axis='Z';scene.vs.bone_swap_forward_axis=False
scene.vs.export_keyframe_scale=False;rig.vs.subdir='.';rig.hide_set(False);rig.hide_viewport=False
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
utils.State.update_scene(scene);utils.make_export_list(scene)
assert bpy.ops.export_scene.smd()=={'FINISHED'}
assert (Path(plan['content'])/plan['dmx']).exists()
report={'source_action':plan['source_action'],'stock_additive_clip_composed':True,'gesture_bones':sorted(gesture),
        'source_rotation_span_degrees':source_span,
        'composed_custom_rotation_peak_degrees':composed_peak,
        'maximum_overlay_strength':plan['overlay_strength'],'frames':16,'duration':.5,
        'source_rate_hz':30,'envelope_starts_ends_zero':True,
        'maximum_authored_hand_goal_error_m':max(v for row in errors for v in row.values()),
        'saved_scene':str(source_scene),'game_graph_executed':False}
(ROOT/'reports/v16_shot_authoring.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
