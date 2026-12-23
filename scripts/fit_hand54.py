"""Fit a hand-local orb anchor over the constrained Persona palm."""
import json,numpy as np
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3
from cloth_pose46 import Gltf
from garment_frames47 import bind_world,native_pose_bank
from book_orientation_v44 import token
g=Gltf(ROOT/'assets/compiled_review/v53_garments.gltf');sk=json.loads((ROOT/'reports/v53_model.json').read_text())['m_modelSkeleton'];names=sk['m_boneName'];rest=bind_world(sk);a=rest[names.index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);meta=parse_kv3(json.loads((ROOT/'reports/v53_model.json').read_text())['m_modelInfo']['m_keyValueText']);cons=meta['BoneConstraintList'];wrist=next(c for c in cons if c['_class']=='COrientConstraint' and c['m_slaves'][0]['m_nBoneHash']==token('hand_R'));finger={c['m_slaves'][0]['m_nBoneHash']:c['m_targets'][0] for c in cons if c['_class']=='CParentConstraint' and c['m_targets'][0]['m_nBoneHash']==token('hand_R')};mapping=json.loads((ROOT/'config/v23_persona_reference.json').read_text())['mapping'];knuckles=[finger[token(mapping['finger_'+n+'_0_R'])]['m_vOffset'] for n in ('middle','index','ring','pinky')];palm=np.mean(knuckles,0)*.5;normal=np.array(json.loads((ROOT/'config/v34_hand_orbs.json').read_text())['right_hand']['palm_normal_hand_local']);normal/=np.linalg.norm(normal);radius=.0624;orbmax=max(v['bounding_radius_m_all_frames'] for v in json.loads((ROOT/'config/v22_animated_orbs.json').read_text()) if isinstance(v,dict))*1.3
bank=[]
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','ability_stand_cast'):
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in np.linspace(0,end,3):
  world=g.worlds(clip,t);native=native_pose_bank(g,sk,world);h=native[names.index('hand_R')].copy();h[:3,:3]=native[names.index('arm_lower_R'),:3,:3]@R.from_quat(wrist['m_targets'][0]['m_qOffset']).as_matrix();native[names.index('hand_R')]=h
  for bone in mapping.values():
   target=finger[token(bone)];m=np.eye(4);m[:3,:3]=h[:3,:3]@R.from_quat(target['m_qOffset']).as_matrix();m[:3,3]=(h@np.r_[np.array(target['m_vOffset'])*.0254,1])[:3];native[names.index(bone)]=m
  for bone in ['hand_R',*mapping.values()]:
   i=names.index(bone);world[g.names[bone]]=np.linalg.inv(a)@native[i]@np.linalg.inv(rest[i])@a@g.rest[g.names[bone]]
  pts=[]
  for p in g.primitives:
   jn=np.array([g.nodes[j]['name'] for j in p['joints']]);mask=np.sum(np.where(np.isin(jn[p['ids']],['hand_R',*mapping.values()]),p['weights'],0),axis=1)>.5;used=np.intersect1d(p['used'],np.flatnonzero(mask))
   if len(used):pts.extend(g.pose(p,world)[used])
  bank.append((clip,float(t),h,np.array(pts)))
def check(offset):
 rows=[]
 for clip,t,h,points in bank:
  center=(np.linalg.inv(a)@h@np.r_[offset*.0254,1])[:3];theta=np.linspace(0,2*np.pi,72,endpoint=False);nativeorbit=np.c_[radius*np.cos(theta),radius*np.sin(theta),np.zeros(len(theta))];orbit=center+nativeorbit@np.linalg.inv(a[:3,:3]).T;clear=float(np.linalg.norm(orbit[:,None]-points[None],axis=2).min()-orbmax);rows.append({'clip':clip,'time':t,'minimum_orb_bound_to_hand_vertex_clearance_m':clear})
 return rows
height=.11
while True:
 offset=palm+normal*height/.0254;rows=check(offset)
 if min(r['minimum_orb_bound_to_hand_vertex_clearance_m'] for r in rows)>.012:break
 height+=.005;assert height<.20
report={'offset_source':offset.tolist(),'palm_center_hand_local_source':palm.tolist(),'palm_hover_height_m':height,'orb_bound_radius_m':orbmax,'orbit_radius_m':radius,'samples':rows,'minimum_sampled_vertex_clearance_m':min(r['minimum_orb_bound_to_hand_vertex_clearance_m'] for r in rows),'native_game_tested':False};(ROOT/'config/v54_hand_fit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

