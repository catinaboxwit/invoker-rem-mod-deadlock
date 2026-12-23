"""Check final compiled clips' actual runtime IK targets, not only FK limbs."""
import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];plan=json.loads((Path(sys.argv[sys.argv.index('--plan')+1]) if '--plan' in sys.argv else ROOT/'config/runtime_v9_plan.json').read_text());tag=plan.get('build_tag','v9');stub=plan.get('review_stub','v9_persona_motion');p=ROOT/f'assets/compiled_review/{stub}.gltf';d=json.loads(p.read_text())
for a in d['animations']:a['name']=a['name'].replace('\\','/').split('/')[-1]
short=p.with_name(stub+'_short.gltf');short.write_text(json.dumps(d));bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(short))
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
for o in scene.objects:
 if o.type=='MESH':o.hide_viewport=True
actions={s.action.name:(s.action,s.action_slot) for t in rig.animation_data.nla_tracks for s in t.strips}
pairs={'leg_L_IKTARGET':'ankle_L','leg_R_IKTARGET':'ankle_R','weaponHand_L':'hand_L','weaponHand_R':'hand_R','weaponPivot':'spine_3','weapon':'attachHand_R'};report=[]
for name in ('weapon_run_n','weapon_run_e','weapon_run_w','weapon_stand_idle','double_jump'):
 action,slot=actions[name];rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=action;rig.animation_data.action_slot=slot
 first,last=action.frame_range;errors={n:0. for n in pairs};sample={n:[] for n in pairs}
 count=next(r['frames'] for r in plan['clips'] if Path(r['override']).stem==name)
 for i in range(count):
  f=first+(last-first)*i/(count-1);scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
  for goal,end in pairs.items():
   a=rig.matrix_world@rig.pose.bones[goal].matrix.translation;b=rig.matrix_world@rig.pose.bones[end].matrix.translation;errors[goal]=max(errors[goal],(a-b).length);sample[goal].append(a.copy())
 report.append({'clip':name,'maximum_compiled_goal_effector_error_m':errors,'goal_motion_m':{n:max((a-b).length for a in values for b in values) for n,values in sample.items()}})
out={'passed':all(max(r['maximum_compiled_goal_effector_error_m'].values())<.003 for r in report),'clips':report,'live_graph_tested':False}
(ROOT/f'reports/{tag}_compiled_ik_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2));assert out['passed']
