"""Exact book-scale skin checks and compiled gaze routing validation."""
import copy,json,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R,Slerp
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from book_orientation_v44 import metadata_string,Driver,token
from cloth_pose46 import Gltf
from garment_frames47 import bind_world,native_pose_bank
from surface_match47 import match
p=json.loads((ROOT/'config/runtime_v52_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];hero=p['hero_model']+'_c';a=read(base/hero,'DATA');b=read(payload/hero,'DATA');sa=a['m_modelSkeleton'];sb=b['m_modelSkeleton']
for k in sa:
 if k not in ('m_nFlag','m_boneSphere'):assert sa[k]==sb[k],k
assert dict(blocks((base/hero).read_bytes())[1])[b'PHYS']==dict(blocks((payload/hero).read_bytes())[1])[b'PHYS']
ma=parse_kv3(metadata_string(dict(blocks((base/hero).read_bytes())[1])[b'DATA']));mb=parse_kv3(metadata_string(dict(blocks((payload/hero).read_bytes())[1])[b'DATA']));oldbook=next(c for c in ma['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27');newbook=next(c for c in mb['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27');back=copy.deepcopy(mb);back['BoneConstraintList'][back['BoneConstraintList'].index(newbook)]=oldbook;assert back==ma
oldvalues=np.array([s['m_outputTransformList'] for s in oldbook['m_inputList']]);newvalues=np.array([s['m_outputTransformList'] for s in newbook['m_inputList']]);assert np.max(abs(newvalues[:,:,:3]-.8*oldvalues[:,:,:3]))<1e-12;assert np.array_equal(newvalues[:,:,3:],oldvalues[:,:,3:])
g0=Gltf(ROOT/'assets/compiled_review/v51_garments.gltf');g1=Gltf(ROOT/'assets/compiled_review/v52_garments.gltf');assert g0.anim.keys()==g1.anim.keys();maps=[]
for i in range(len(g0.primitives)):
 x,y=g0.primitives[i],g1.primitives[i]
 if i in (5,6,7):
  xx=x.copy();jn=np.array([g0.nodes[j]['name'] for j in x['joints']]);grip=np.sum(np.where(jn[x['ids']]=='pillow_0',x['weights'],0),axis=1);sc=.8+.2*grip;pivot=g0.rest[g0.names['pillow_1'],:3,3];expected=pivot+sc[:,None]*(x['positions']-pivot)
  # Closed pages share UVs and coincident rest positions but have different
  # page bones. Preserve those identities when matching compiler vertex order.
  import hashlib
  def signature(g,p):
   basis=np.array([np.frombuffer(hashlib.sha256(g.nodes[j]['name'].encode()).digest()[:12],dtype='<u4')/4294967295. for j in p['joints']]);return np.sum(basis[p['ids']]*p['weights'][:,:,None],axis=1)
  xx['positions']=expected+signature(g0,x)*10;yy=y.copy();yy['positions']=y['positions']+signature(g1,y)*10;m=match(xx,yy);assert np.array_equal(x['weights'],y['weights'][m]);err=float(np.linalg.norm(expected-y['positions'][m],axis=1).max());assert err<.001,(i,err)
 else:m=match(x,y)
 maps.append(m)
 if i not in (5,6,7):assert np.max(abs(x['positions']-y['positions'][m]))<1e-6;assert np.array_equal(x['weights'],y['weights'][m])
for orb in ('quas','wex','exort'):
 name=f'particles/invoker_rem/reading36/{orb}_model.vpcf_c';old=read(base/name,'DATA');new=read(payload/name,'DATA');back=copy.deepcopy(new);added=back['m_PreEmissionOperators'][-8:];back['m_PreEmissionOperators']=back['m_PreEmissionOperators'][:-8];back.pop('m_PreEmissionOperators',None) if 'm_PreEmissionOperators' not in old else None;back['m_Operators'][-2]['m_vInput1']=old['m_Operators'][-2]['m_vInput1'];back['m_Operators'][-1]['m_vecRotation']['m_FloatComponentZ']=old['m_Operators'][-1]['m_vecRotation']['m_FloatComponentZ'];assert back==old
 assert added[0]['m_vInput1']['m_nType']=='PVEC_TYPE_CLOSEST_CAMERA_POSITION';assert added[1]['m_vInput1']['m_nControlPoint']==3;assert added[2]['m_flInterpolation']['m_flLiteralValue']==.1;assert added[2]['m_nInputCP']==30 and added[2]['m_nOutputCP']==31
 assert added[7]['m_vInput1']['m_vCPRelativeDir']==[1.,0.,0.] and added[7]['m_vInput1']['m_nControlPoint']==34;assert added[5]['m_nHeadLocation']==33 and added[6]['m_nHeadLocation']==31;assert added[6]['m_flInterpolation']['m_nControlPoint']==15;assert new['m_Operators'][-1]['m_vecRotation']['m_FloatComponentZ']['m_flOutput1']==90.
# Reconstruct the native pose-space rotations/positions against the actual
# compiled inverse binds; no scale output field is assumed to work.
def posed(g,sk,driver,world):
 native=native_pose_bank(g,sk,world);rest=bind_world(sk);ns=sk['m_boneName'];pillow=ns.index('pillow_1');root=ns.index('root_motion');A=rest[root]@np.linalg.inv(g.rest[g.names['root_motion']]);values=driver.at(float((np.linalg.inv(native[ns.index('tail_7')])@native[ns.index('tail_8')])[2,3]/.0254));out=world.copy();lookup={token(n):n for n in ns}
 for s,t in zip(driver.c['m_slaves'],values):
  n=lookup[s['m_nBoneHash']];i=ns.index(n);m=np.eye(4);m[:3,:3]=R.from_quat(t[4:8]).as_matrix();m[:3,3]=t[:3]*.0254;target=native[pillow]@m;out[g.names[n]]=np.linalg.inv(A)@target@np.linalg.inv(rest[i])@A@g.rest[g.names[n]]
 pivot=(np.linalg.inv(A)@np.r_[native[pillow,:3,3],1])[:3];return out,pivot
rows=[];maxerror=0
for clip in ('weapon_stand_idle','weapon_run_n','weapon_to_occ_idle','out_of_combat_stand_idle','double_jump'):
 anim=g0.anim[clip];end=max(float(g0.acc(s['input'])[-1,0]) for s in anim['samplers'])
 for t in np.linspace(0,end,9):
  wa,origin=posed(g0,sa,Driver(oldbook),g0.worlds(clip,t));wb,_=posed(g1,sb,Driver(newbook),g1.worlds(clip,t));x=g0.primitives[5];y=g1.primitives[5];pts0=g0.pose(x,wa)[x['used']];pts1=g1.pose(y,wb)[maps[5][x['used']]];error=float(np.linalg.norm(pts1-(origin+.8*(pts0-origin)),axis=1).max());maxerror=max(maxerror,error);rows.append({'clip':clip,'time':float(t),'max_uniform_scale_error_m':error,'old_floor_min_m':float(pts0[:,1].min()),'new_floor_min_m':float(pts1[:,1].min())})
assert maxerror<.002,maxerror
# A quaternion lag remains well-defined through half-turns and pitch changes.
lag=[]
for degrees in (45,90,179.9,180):
 current=R.identity();target=R.from_euler('zy',[degrees,25],degrees=True);errors=[]
 for frame in range(120):current=Slerp([0,1],R.from_quat([current.as_quat(),target.as_quat()]))([.1])[0];errors.append(float((target.inv()*current).magnitude()))
 assert np.isfinite(errors).all() and errors[-1]<1e-4 and all(b<=a+1e-8 for a,b in zip(errors,errors[1:]));lag.append({'target_degrees':degrees,'frames_to_90_percent':next(i+1 for i,e in enumerate(errors) if e<.1*float(target.magnitude()))})
for angle in (0.,90.,179.9,180.):
 for u in np.linspace(0,1,31):
  q=Slerp([0,1],R.from_rotvec([[0.,0.,0.],[0.,0.,math.radians(angle)]]))([u])[0];assert np.isfinite(q.as_quat()).all() and abs(np.linalg.norm(q.apply([1,0,0]))-1)<1e-6
assert np.linalg.norm(R.from_euler('z',90,degrees=True).apply([0,-1,0])-[1,0,0])<1e-6
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};changed=sorted(n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes());assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}
report={'passed':True,'compiled_resources':len(owned),'changed_resources':changed,'all_physics_exact51':True,'all_skeleton_binds_and_order_exact51':True,'only_book_translations_changed_in_metadata':True,'book_pose_samples':rows,'book_scale_factor':.8,'maximum_compiled_scale_error_m':maxerror,'native_camera_position_and_quaternion_lag':True,'gaze_axis_correction_degrees':90,'lag_tests':lag,'orb_orbits_sizes_fx_idles_and_hand_state_preserved':True,'native_game_tested':False,'payload_hashes':{n:__import__('hashlib').sha256((payload/n).read_bytes()).hexdigest() for n in changed}};(ROOT/'reports/v52_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT52 PASSED; compiled book scale error',maxerror,'m;',len(rows),'poses')
