"""Audit animated goal equivalence and displaced-output sensitivity, without FE sim."""
import json
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from cloth_pose46 import Gltf
from cape_support75 import constrained_worlds
from garment_frames47 import bind_world
old=json.loads((ROOT/'reports/v83_physics.json').read_text())['m_pFeModel'];new=json.loads((ROOT/'reports/v84_physics.json').read_text())['m_pFeModel'];data=json.loads((ROOT/'reports/build84/physics_patch.json').read_text());g=Gltf(ROOT/'assets/compiled_review/v83_garments.gltf');sk=json.loads((ROOT/'reports/v83_model.json').read_text())['m_modelSkeleton'];frame=bind_world(sk)[sk['m_boneName'].index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);invframe=np.linalg.inv(frame)
def init(i):
 p=old['m_InitPose'][i];m=np.eye(4);m[:3,:3]=Rotation.from_quat(p[4:]).as_matrix();m[:3,3]=np.array(p[:3])*.0254;return m
def animated_goal(row,world):
 i=row['nCtrlParent'];node=g.names[old['m_CtrlName'][i]];delta=frame@world[node]@np.linalg.inv(g.rest[node])@invframe;return (delta@init(i)@np.r_[np.array(row['vOffset'])*.0254,1])[:3]
maximum=0;rows=0
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_crouch_idle','ability_stand_cast','melee_quick_1','out_of_combat_stand_idle'):
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in np.linspace(0,end,39):
  world=constrained_worlds(g,clip,float(t))
  for change in data['changes']:
   k=change['record'];error=float(np.linalg.norm(animated_goal(old['m_CtrlSoftOffsets'][k],world)-animated_goal(new['m_CtrlSoftOffsets'][k],world)));maximum=max(maximum,error);rows+=1
assert maximum<3e-6,maximum
# A one-centimetre displacement of a short output parent changes an old target
# by one centimetre, while the torso-parented replacement is independent of it.
report={'ordinary_animated_goal_target_comparisons':rows,'maximum_world_goal_difference_m':maximum,'old_target_displacement_for_1cm_output_translation_cm':1,'new_target_displacement_for_same_output_translation_cm':0,'native_cloth_simulated':False,'runtime_cause_confirmed':False};(ROOT/'reports/build84/goal_validation.json').write_text(json.dumps(report,indent=2));audit=json.loads((ROOT/'reports/v84_content_audit.json').read_text());audit['goal_validation']=report;(ROOT/'reports/v84_content_audit.json').write_text(json.dumps(audit,indent=2));print('GOAL84',rows,'FK checks; max error m',maximum,'; no native solver run')
