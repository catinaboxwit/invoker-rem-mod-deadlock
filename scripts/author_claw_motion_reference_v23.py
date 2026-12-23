"""Recover separate finger skin/binds and Persona idle/run rotations from original rigs."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
ROOT=Path(__file__).resolve().parents[1];scene=bpy.context.scene;scene.render.fps=30;scene.render.fps_base=1
rig=bpy.data.objects['Rem_Rig'];rig.animation_data_clear();rig.data.pose_position='REST'
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
def load(path):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/path));objects=set(bpy.data.objects)-before;arm=next(o for o in objects if o.type=='ARMATURE');actions={s.action.name:(s.action,s.action_slot) for t in arm.animation_data.nla_tracks for s in t.strips} if arm.animation_data else {};arm.animation_data_clear();return objects,arm,actions
objects,source,unused=load('assets/invoker_persona/full/invoker_kid.gltf');source.data.pose_position='REST';donor=max((o for o in objects if o.type=='MESH' and not o.name.startswith('Icosphere')),key=lambda o:len(o.data.vertices));assert len(donor.data.vertices)==5254
scope={'__name__':'finger_reference','__file__':str(ROOT/'scripts/build_invoker_rem.py')};exec((ROOT/'scripts/build_invoker_rem.py').read_text().split('bpy.ops.wm.read_factory_settings')[0],scope);scope['common']=set(source.data.bones.keys())&set(rig.data.bones.keys());fit={n:scope['frame_transform'](n,source,rig) for n in scope['common']}
names=[b.name for b in source.data.bones if b.name.startswith('finger_') and b.name.endswith('_R')];mapping={n:'iv_hand23_'+n for n in names};rest={b.name:source.matrix_world@b.matrix_local for b in source.data.bones};targetrest={b.name:rig.matrix_world@b.matrix_local for b in rig.data.bones};frames={}
handfit=targetrest['hand_R']@Matrix.Scale(.44,4)@rest['hand_R'].inverted()
for n in names:
 b=source.data.bones[n];m=handfit@rest[n];f=m.to_quaternion().to_matrix().to_4x4();f.translation=m.translation;frames[n]=f
weights=[];geometry=[];groups={g.index:g.name for g in donor.vertex_groups}
for v in donor.data.vertices:
 row=[(groups[g.group],g.weight) for g in v.groups if g.weight>1e-8]
 if not any(n in mapping or n=='hand_R' for n,w in row):continue
 point=Vector();oldpoint=Vector();normal=Vector();total=sum(w for n,w in row)
 for n,w in row:
  oldfit=fit[scope['fit_anchor'](n,source)];newfit=handfit if n in mapping or n=='hand_R' else oldfit;point+=(newfit@donor.matrix_world@v.co)*(w/total);oldpoint+=(oldfit@donor.matrix_world@v.co)*(w/total);normal+=(newfit.to_3x3().inverted().transposed()@donor.matrix_world.to_3x3()@v.normal)*(w/total)
 geometry.append({'vertex':v.index,'position_source':list(point*39.37007874015748),'old_position_source':list(oldpoint*39.37007874015748),'normal':list(normal.normalized())})
 out={}
 for n,w in row:
  dest=mapping.get(n,scope['target_name'](n,rig)[0]);out[dest]=out.get(dest,0.)+w
 weights.append({'vertex':v.index,'weights':out})
def quat(q):return [q.x,q.y,q.z,q.w]
def matrix(m):return [list(r) for r in m]
rotation=Matrix.Rotation(math.pi/2,4,'Z');nativeworld={n:rotation@f for n,f in frames.items()}
for m in nativeworld.values():m.translation*=39.37007874015748
parent={n:(mapping[source.data.bones[n].parent.name] if source.data.bones[n].parent.name in mapping else 'hand_R') for n in names}
idleobjects,idle,actions=load('assets/invoker_persona/idle_reference/invoker_idle.gltf');idle.animation_data_create();idle.animation_data.action,idle.animation_data.action_slot=actions['idle_anim'];scene.frame_set(0);bpy.context.view_layer.update()
idleRest={b.name:idle.matrix_world@b.matrix_local for b in idle.data.bones};idlePose={b.name:idle.matrix_world@b.matrix for b in idle.pose.bones}
desiredHand=idlePose['hand_R'].to_quaternion()@idleRest['hand_R'].to_quaternion().inverted()@targetrest['hand_R'].to_quaternion()
fingerrot={};fingerpos={}
for n in names:
 local=idlePose['hand_R'].inverted()@idlePose[n];fingerrot[mapping[n]]=quat(local.to_quaternion());fingerpos[mapping[n]]=list(local.translation*.44*39.37007874015748)
selected=['spine_0','spine_1','spine_2','spine_3','neck_0','head','clavicle_R','arm_upper_R','arm_lower_R','hand_R']
def retargetBasis(arm,restworld):
 world={n:arm.matrix_world@arm.pose.bones[n].matrix for n in restworld};wanted={n:world[n].to_quaternion()@restworld[n].to_quaternion().inverted()@targetrest[n].to_quaternion() for n in selected+['pelvis']};out={}
 for n in selected:
  b=rig.data.bones[n];localrest=targetrest[b.parent.name].to_quaternion().inverted()@targetrest[n].to_quaternion();out[n]=localrest.inverted()@(wanted[b.parent.name].inverted()@wanted[n])
 return out
idle_basis=retargetBasis(idle,idleRest)
runobjects,run,actions=load('assets/invoker_persona/animation_reference/invoker_animations.gltf');runRest={b.name:run.matrix_world@b.matrix_local for b in run.data.bones};run.animation_data_create();run.animation_data.action,run.animation_data.action_slot=actions['run_anim'];samples=[]
for f in range(33):
 scene.frame_set(f);bpy.context.view_layer.update();basis=retargetBasis(run,runRest);samples.append({n:quat(idle_basis[n].inverted()@basis[n]) for n in selected})
report={'mapping':mapping,'parents':parent,'bind_world_native':{mapping[n]:matrix(m) for n,m in nativeworld.items()},'display_bind_world_native':{n:matrix(rotation@targetrest[n]) for n in selected},'finger_rotations_relative_hand':fingerrot,'finger_positions_relative_hand_source':fingerpos,'restored_weights':weights,'refitted_hand_geometry':geometry,'uniform_hand_scale':.44,'source_finger_names':names,'source_idle':'idle_anim frame 0','movement_source':'run_anim frames 0..32','movement_source_rate':30,'movement_deltas_display':samples,'movement_bones':selected,'all_five_fingers_independent':True}
(ROOT/'config/v23_persona_reference.json').write_text(json.dumps(report,indent=2));print('RECOVERED',len(names),'independent finger bones and',len(weights),'weighted hand vertices',flush=True)
