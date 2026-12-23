"""Grounded Persona posture retargeting on native Rem animation contracts.

Keeps motion timing and toe contact trajectories; solves the longer human calf
with two-link IK rather than translating the foot away from its contact path.
"""
import json,math,shutil
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Slerp
from runtime_common import ROOT,parse_kv3,save
from v23_native import dm,R,channels,sample,set_layer,hierarchy,worlds,transform
prior=json.loads((ROOT/'config/runtime_v31_plan.json').read_text());p=json.loads(json.dumps(prior));p.update(version='0.1.0-runtime-test.32-persona-posture',base='staging/v31_compiled')
for k in ('content','game'):
 p[k]=p[k].replace('invoker_rem_book31','invoker_rem_book32');shutil.copytree(prior[k],p[k],dirs_exist_ok=True)
ref=json.loads((ROOT/'config/v32_posture_reference.json').read_text());axis=R.from_euler('z',90,degrees=True);persona={n:np.array(v) for n,v in ref['persona_idle'].items()}
neck_rules=json.loads((ROOT/'config/v21_garment_dynamics.json').read_text())['neck_constraints']
def visible_head(w):
 copied={n:m.copy() for n,m in w.items()}
 for rule in neck_rules:
  slave,target=rule['children'];n=slave['parent_bone'];goal=(copied[target['parent_bone']]@np.r_[target['relative_origin'],1])[:3];shift=(goal-copied[n][:3,3])*slave['weight'];copied[n][:3,3]+=shift
  if n=='neck_0':copied['head'][:3,3]+=shift
 return copied['head'][:3,3]
for m in persona.values():m[:3,3]=axis.apply(m[:3,3]*.44/.0254);m[:3,:3]=axis.as_matrix()@m[:3,:3]
def norm(v):return v/max(np.linalg.norm(v),1e-12)
def align(a,b):
 a,b=norm(a),norm(b);v=np.cross(a,b);c=np.clip(a@b,-1,1)
 if np.linalg.norm(v)<1e-9:return R.identity() if c>0 else R.from_rotvec(norm(np.cross(a,[1,0,0] if abs(a[0])<.9 else [0,1,0]))*math.pi)
 return R.from_rotvec(norm(v)*math.acos(c))
def state(j,chs,t):
 out={n:transform(v['transform']) for n,v in j.items()}
 for (n,a),ch in chs.items():
  if n not in out:continue
  if a=='position':out[n][:3,3]=sample(ch,t)
  elif a=='orientation':out[n][:3,:3]=R.from_quat(sample(ch,t)).as_matrix()
 return out
template=ROOT/'assets/rem/v9_clip_templates';d=dm.load(str(template/'weapon_stand_idle.dmx'));j,parents=hierarchy(next(e for e in d.elements if e.type=='DmeModel'));c=channels(d);neutral=state(j,c,0);original=worlds(j,parents,neutral);modified={n:m.copy() for n,m in neutral.items()};spine_delta={}
for n,nextname in zip(['spine_0','spine_1','spine_2','spine_3'],['spine_1','spine_2','spine_3','neck_0']):
 w=worlds(j,parents,modified);direction=w[nextname][:3,3]-w[n][:3,3];wanted=persona[nextname][:3,3]-persona[n][:3,3];newrot=align(direction,wanted)*R.from_matrix(w[n][:3,:3]);local=R.from_matrix(w[parents[n]][:3,:3]).inv()*newrot;spine_delta[n]=R.from_matrix(neutral[n][:3,:3]).inv()*local;modified[n][:3,:3]=local.as_matrix()
lift=(persona['pelvis'][2,3]-original['pelvis'][2,3]);leg={}
for side in ('L','R'):
 upper,lower,ankle,ball=[n+'_'+side for n in ('leg_upper','leg_lower','ankle','ball')];a=original[ball][:3,3]-original[ankle][:3,3];b=persona[ball][:3,3]-persona[ankle][:3,3];desired=align(a,b)*R.from_matrix(original[ankle][:3,:3]);leg[side]={'length_upper':float(np.linalg.norm(persona[lower][:3,3]-persona[upper][:3,3])),'length_lower':float(np.linalg.norm(persona[ankle][:3,3]-persona[lower][:3,3])),'length_foot':float(np.linalg.norm(b)),'toe_clearance_source':(.03271 if side=='L' else .02642)/.0254,'ankle_rotation_offset':(R.from_matrix(original[ankle][:3,:3]).inv()*desired).as_quat().tolist()}
 target_axis=norm(persona[ankle][:3,3]-persona[upper][:3,3]);pole=persona[lower][:3,3]-persona[upper][:3,3];pole=norm(pole-target_axis*(pole@target_axis));hiplocal=R.from_matrix(original['pelvis'][:3,:3]).inv().apply(persona[upper][:3,3]-persona['pelvis'][:3,3]);leg[side].update(preferred_axis_world=target_axis.tolist(),preferred_knee_pole_world=pole.tolist(),hip_local_offset=(hiplocal-neutral[upper][:3,3]).tolist())
inventory=json.loads((ROOT/'config/v32_pose_source_inventory.json').read_text());rows=[dict(r) for r in inventory if not r['additive']]
reports=[]
for row in rows:
 stance=row['name'].startswith(('weapon_stand','weapon_run','weapon_crouch','ability_run','item_run','item_stand','ability_stand_idle','turn_','crouch_turn_','ooc_turn_')) or row['name'] in ('out_of_combat_stand_idle','weapon_to_occ_idle','pillow_toss_stand_idle','out_of_combat_shoot_idle')
 doc=dm.load(row['source_dmx']);j,par=hierarchy(next(e for e in doc.elements if e.type=='DmeModel'));chs=channels(doc);times=sorted({float(t) for ch in chs.values() for t in ch['log']['layers'][0]['times']});cache={};errors=[];clamps=0;defaults={n:transform(v['transform']) for n,v in j.items()};curves={}
 for (n,attr),ch in chs.items():
  if n not in defaults or attr not in ('position','orientation'):continue
  layer=ch['log']['layers'][0];ts=np.array([float(t) for t in layer['times']]);vs=np.array([list(v) for v in layer['values']]);tt=np.clip(times,ts[0],ts[-1])
  if attr=='position':curves[n,attr]=np.column_stack([np.interp(tt,ts,vs[:,k]) for k in range(3)])
  else:curves[n,attr]=(R.from_quat(np.repeat(vs,len(times),axis=0)) if len(ts)==1 else Slerp(ts,R.from_quat(vs))(tt)).as_matrix()
 max_pelvis_adjust=0.;max_book_reach_error=0.
 for ti,t in enumerate(times):
  local={n:m.copy() for n,m in defaults.items()}
  for (n,attr),curve in curves.items():
   if attr=='position':local[n][:3,3]=curve[ti]
   else:local[n][:3,:3]=curve[ti]
  old=worlds(j,par,local);old_visible_head=visible_head(old);desired=old['pelvis'].copy();desired[2,3]+=lift;local['pelvis']=(np.linalg.inv(old[par['pelvis']])@desired)
  if stance:
   for n,q in spine_delta.items():local[n][:3,:3]=(R.from_matrix(local[n][:3,:3])*q).as_matrix()
  body_rotation=R.from_matrix(old['pelvis'][:3,:3])*R.from_matrix(original['pelvis'][:3,:3]).inv()
  for side in ('L','R'):local['leg_upper_'+side][:3,3]+=np.array(leg[side]['hip_local_offset'])
  # A consistent human calf length must also survive crouches, mantles and
  # airborne poses. Move the pelvis only when a target falls outside reach,
  # rather than stretching a limb or losing its existing contact trajectory.
  w=worlds(j,par,local);start_pelvis=w['pelvis'][:3,3].copy();pelvis_position=start_pelvis.copy();limits=[]
  for side in ('L','R'):
   up,an,ba=[n+'_'+side for n in ('leg_upper','ankle','ball')];sp=leg[side];rotation=R.from_matrix(old[an][:3,:3])*R.from_quat(sp['ankle_rotation_offset']);toe=old[ba][:3,3].copy();toe[2]+=sp['toe_clearance_source'];footlocal=norm(local[ba][:3,3])*sp['length_foot'];ankle_target=toe-rotation.apply(footlocal);center=ankle_target-(w[up][:3,3]-start_pelvis);limits.append((center,sp['length_upper']+sp['length_lower']-.006))
  for _ in range(12):
   for center,radius in limits:
    delta=pelvis_position-center;distance=np.linalg.norm(delta)
    if distance>radius:pelvis_position=center+delta*(radius/distance)
  max_pelvis_adjust=max(max_pelvis_adjust,float(np.linalg.norm(pelvis_position-start_pelvis))*.0254);desired=w['pelvis'].copy();desired[:3,3]=pelvis_position;local['pelvis']=np.linalg.inv(w[par['pelvis']])@desired
  for side in ('L','R'):
   up,lo,an,ba=[n+'_'+side for n in ('leg_upper','leg_lower','ankle','ball')];spec=leg[side];L1,L2=spec['length_upper'],spec['length_lower'];local[lo][:3,3]=norm(local[lo][:3,3])*L1;local[an][:3,3]=norm(local[an][:3,3])*L2;local[ba][:3,3]=norm(local[ba][:3,3])*spec['length_foot'];w=worlds(j,par,local);hip=w[up][:3,3];rot=R.from_matrix(old[an][:3,:3])*R.from_quat(spec['ankle_rotation_offset']);toe=old[ba][:3,3].copy();toe[2]+=spec['toe_clearance_source'];ank=toe-rot.apply(local[ba][:3,3]);direction=norm(ank-hip);distance=np.linalg.norm(ank-hip);d0=distance;distance=np.clip(distance,abs(L1-L2)+.01,L1+L2-.005)
   if abs(distance-d0)>.001:clamps+=1
   # Preserve the original animated knee plane, with Persona-facing fallback.
   # Transport the Persona's anatomical knee plane with the body, rather
   # than inheriting the animal rig's near-singular folded knee plane.
   refaxis=body_rotation.apply(spec['preferred_axis_world']);refpole=body_rotation.apply(spec['preferred_knee_pole_world']);pole=align(refaxis,direction).apply(refpole)
   along=(L1*L1-L2*L2+distance*distance)/(2*distance);height=math.sqrt(max(0,L1*L1-along*along));knee=hip+direction*along+norm(pole)*height
   current=body_rotation*R.from_matrix(original[up][:3,:3]);goal=align(current.apply(local[lo][:3,3]),knee-hip)*current;local[up][:3,:3]=(R.from_matrix(w[par[up]][:3,:3]).inv()*goal).as_matrix();w=worlds(j,par,local);current=body_rotation*R.from_matrix(original[lo][:3,:3]);goal=align(current.apply(local[an][:3,3]),ank-w[lo][:3,3])*current;local[lo][:3,:3]=(R.from_matrix(w[up][:3,:3]).inv()*goal).as_matrix();w=worlds(j,par,local);local[an][:3,:3]=(R.from_matrix(w[lo][:3,:3]).inv()*rot).as_matrix();w=worlds(j,par,local);toe_rot=(rot*R.from_matrix(old[an][:3,:3]).inv()*R.from_matrix(old[ba][:3,:3]));local[ba][:3,:3]=(rot.inv()*toe_rot).as_matrix();w=worlds(j,par,local);errors.append(float(np.linalg.norm(w[ba][:3,3]-toe))*.0254)
  w=worlds(j,par,local)
  book_blend=1. if row['name']=='out_of_combat_stand_idle' else (max(0.,min(1.,(t-.5)/.6)) if row['name']=='weapon_to_occ_idle' else 0.)
  book_blend=book_blend*book_blend*(3-2*book_blend)
  if book_blend>0:
   # Keep the native book choreography relative to the visible head, rather
   # than lifting it with the changed torso's unconstrained arm endpoint.
   head_delta=visible_head(w)-old_visible_head;up,lo,hand='arm_upper_L','arm_lower_L','hand_L';target=w[hand][:3,3]*(1-book_blend)+(old[hand][:3,3]+head_delta)*book_blend;shoulder=w[up][:3,3];L1=np.linalg.norm(local[lo][:3,3]);L2=np.linalg.norm(local[hand][:3,3]);direction=norm(target-shoulder);distance=np.linalg.norm(target-shoulder);safe=np.clip(distance,abs(L1-L2)+.01,L1+L2-.01);shift=direction*(distance-safe)
   target=shoulder+direction*safe;distance=safe
   max_book_reach_error=max(max_book_reach_error,float(np.linalg.norm(shift))*.0254);oldaxis=norm(old[hand][:3,3]-old[up][:3,3]);pole=old[lo][:3,3]-old[up][:3,3];pole-=oldaxis*(pole@oldaxis)
   if np.linalg.norm(pole)<.05:
    reference_axis=norm(original[hand][:3,3]-original[up][:3,3]);reference_pole=original[lo][:3,3]-original[up][:3,3];reference_pole-=reference_axis*(reference_pole@reference_axis);pole=(R.from_matrix(old[up][:3,:3])*R.from_matrix(original[up][:3,:3]).inv()).apply(reference_pole);pole-=oldaxis*(pole@oldaxis)
   pole=norm(align(oldaxis,direction).apply(pole));along=(L1*L1-L2*L2+distance*distance)/(2*distance);elbow=shoulder+direction*along+pole*math.sqrt(max(0,L1*L1-along*along));current=R.from_matrix(old[up][:3,:3]);goal=align(current.apply(local[lo][:3,3]),elbow-shoulder)*current;local[up][:3,:3]=(R.from_matrix(w[par[up]][:3,:3]).inv()*goal).as_matrix();w=worlds(j,par,local);current=R.from_matrix(old[lo][:3,:3]);goal=align(current.apply(local[hand][:3,3]),target-w[lo][:3,3])*current;local[lo][:3,:3]=(R.from_matrix(w[up][:3,:3]).inv()*goal).as_matrix();w=worlds(j,par,local)
  for end in ('head','hand_L'):
   local[end][:3,:3]=(R.from_matrix(w[par[end]][:3,:3]).inv()*R.from_matrix(old[end][:3,:3])).as_matrix();w=worlds(j,par,local)
  # Bake the existing hand/prop relationships after changing the torso frame.
  for control,anchor in [('weaponPivot','spine_3'),('weapon','attachHand_R'),('weaponHand_R','hand_R'),('weaponHand_L','hand_L')]:
   if control not in w or anchor not in w:continue
   target=old[control].copy();target[:3,3]+=w[anchor][:3,3]-old[anchor][:3,3];local[control]=np.linalg.inv(w[par[control]])@target if control in par else target;w=worlds(j,par,local)
  cache[t]=local
 changed=['pelvis','spine_0','spine_1','spine_2','spine_3','head','arm_upper_L','arm_lower_L','hand_L','weaponPivot','weapon','weaponHand_R','weaponHand_L']+[n+'_'+s for s in ('L','R') for n in ('leg_upper','leg_lower','ankle','ball')]
 for n in changed:
  for attr in ('position','orientation'):
   ch=chs.get((n,attr))
   if ch is None:continue
   ts=[float(t) for t in ch['log']['layers'][0]['times']];values=[cache[t][n][:3,3].copy() if attr=='position' else R.from_matrix(cache[t][n][:3,:3]).as_quat() for t in ts]
   if attr=='orientation':
    for i in range(1,len(values)):
     if np.dot(values[i-1],values[i])<0:values[i]=-values[i]
   set_layer(ch,values)
  # All remaining channels, root motion, timing and events stay untouched.
 row['dmx']='models/invoker_rem/posture32/'+row['name']+'.dmx';out=Path(p['content'])/row['dmx'];out.parent.mkdir(parents=True,exist_ok=True);doc.write(str(out),'binary',9);clip=parse_kv3(Path(row['source_clip']).read_text());clip['m_sourceFilename']=row['dmx'];save(Path(p['content'])/row['override'],clip);reports.append({'clip':row['name'],'samples':len(times),'persona_spine_bias_applied':stance,'maximum_toe_path_error_m':max(errors),'maximum_reach_pelvis_adjustment_m':max_pelvis_adjust,'maximum_reading_target_reach_error_m':max_book_reach_error,'reach_clamps':clamps,'modified_bones':changed});print('AUTHORED',row['name'],'toe error',max(errors),'clamps',clamps,flush=True)
p['clips']=rows;(ROOT/'config/runtime_v32_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v32_posture.json').write_text(json.dumps({'source':'Original Persona idle bone positions at scale .44','pelvis_lift_source':lift,'pelvis_lift_m':lift*.0254,'spine_local_rotation_corrections':{n:q.as_quat().tolist() for n,q in spine_delta.items()},'legs':leg,'native_sampling_skeleton_and_render_bind_unchanged':True,'airborne_motion_and_native_additive_clips_preserved':True,'clips':reports},indent=2));print('AUTHORED posture clips',len(rows),flush=True)
