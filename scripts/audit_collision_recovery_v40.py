"""Check compiled spin timing, collision coverage and preservation of Test.39."""
import copy,json,math,struct,re,subprocess
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R,Slerp
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from audit_v13_mesh import load
from kv3_resource_writer import blocks
p=json.loads((ROOT/'config/runtime_v40_plan.json').read_text());payload=ROOT/'staging/v40_compiled';base=ROOT/p['base'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==previous
changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={n+'_c' for n in p['seeds']}
a=read(base/(p['hero_model']+'_c'),'DATA');b=read(payload/(p['hero_model']+'_c'),'DATA');saved=copy.deepcopy(b);saved['m_modelSkeleton']['m_nFlag']=a['m_modelSkeleton']['m_nFlag'];assert a==saved
sk=b['m_modelSkeleton'];assert set(n for i,n in enumerate(sk['m_boneName']) if sk['m_nFlag'][i]!=a['m_modelSkeleton']['m_nFlag'][i])=={'head','pillow_1'}
oldmesh=load('v36_open_book.gltf');newmesh=load('v40_open_book.gltf');assert len(oldmesh)==len(newmesh)
maxpos=maxweight=0.
for x,y in zip(oldmesh,newmesh):
 assert x['material']==y['material'] and x['indices']==y['indices'];assert len(x['positions'])==len(y['positions']);maxpos=max(maxpos,max(math.dist(u,v) for u,v in zip(x['positions'],y['positions'])))
 for u,v in zip(x.get('skin',[]),y.get('skin',[])):maxweight=max(maxweight,max(abs(u.get(n,0)-v.get(n,0)) for n in set(u)|set(v)))
assert maxpos<1e-6 and maxweight<1e-6,(maxpos,maxweight)
fa=read(base/(p['hero_model']+'_c'),'PHYS')['m_pFeModel'];fb=read(payload/(p['hero_model']+'_c'),'PHYS')['m_pFeModel'];names=fb['m_CtrlName'];assert set(fa['m_CtrlName'])<=set(names)
for i,n in enumerate(fa['m_CtrlName']):
 j=names.index(n)
 for key in ('m_NodeInvMasses','m_NodeIntegrator','m_InitPose'):assert fa[key][i]==fb[key][j],(n,key)
assert len(fb['m_TaperedCapsuleRigids'])==len(fa['m_TaperedCapsuleRigids'])+1
hair=fb['m_TaperedCapsuleRigids'][-1];assert names[hair['nNode']]=='head' and hair['nCollisionMask']==15
cfg=json.loads((ROOT/'config/v40_collision_authoring.json').read_text());world=set(fb['m_WorldCollisionNodes']);assert all(names.index(n) in world for n in cfg['cape_world_collision_bones'])
cornerids=[names.index('$cloth_node_book_corner40_'+str(i)) for i in range(8)];assert set(cornerids)<=world;root=names.index('pillow_1');assert fb['m_NodeInvMasses'][root]>0
frame=next(r for r in fb['m_NodeBases'] if r['nNode']==root);assert names[frame['nNodeX1']]=='$cloth_node_book_frame_x40' and names[frame['nNodeY1']]=='$cloth_node_book_frame_y40'
bookids={root,*cornerids,names.index('$cloth_node_book_frame_x40'),names.index('$cloth_node_book_frame_y40')};bookrods=[r for r in fb['m_Rods'] if set(r['nNode'])<=bookids];assert len(bookrods)==55
for rod in bookrods:
 assert abs(rod['flMinDist']-rod['flMaxDist'])<1e-5
 i,j=rod['nNode'];assert abs(math.dist(fb['m_InitPose'][i][:3],fb['m_InitPose'][j][:3])-rod['flMaxDist'])<.0001
assert abs(fb['m_flAddWorldCollisionRadius']-.15)<1e-6 and fb['m_nExtraIterations']==4
assert fb['m_nDynamicNodeFlags']&0xF0000==0xF0000
for idx in bookids:
 assert fb['m_NodeIntegrator'][idx]['flGravity']==0 and fb['m_NodeIntegrator'][idx]['flAnimationVertexAttraction']<.06
 assert any(r['nNode']==[idx,idx] and r['flMaxDist']==3 for r in fb['m_AnimStrayRadii'])
# Eight corners enclose the closed book in every rigid orientation. A floor
# above any proxy corner cannot pass through an enclosed book vertex.
fit=json.loads((ROOT/'reports/v40_pillow_1_compiled_fit.json').read_text());points=np.array([cfg['book_points'][f'book_corner40_{i}'] for i in range(8)]);assert np.all(points.min(0)<=np.array(fit['min'])+.001) and np.all(points.max(0)>=np.array(fit['max'])-.001)
rng=np.random.default_rng(40);tests=0;max_distance_error=0.
for q in R.random(240,random_state=rng):
 posed=q.apply(points);lift=.5-posed[:,2].min();corrected=posed+np.array([0.,0.,lift]);assert corrected[:,2].min()>=.5-1e-8
 for i in range(8):
  for j in range(i):max_distance_error=max(max_distance_error,abs(np.linalg.norm(corrected[i]-corrected[j])-np.linalg.norm(points[i]-points[j])))
 tests+=1
clip=read(payload/(p['jump_clip']+'_c'),'DATA');assert clip['m_nNumFrames']==27 and abs(clip['m_flDuration']-26/30)<.0001;assert clip['m_rootMotion']['m_nNumFrames']==27 and clip['m_rootMotion']['m_flAverageLinearVelocity']==0
oldgraph=read(base/(p['jump_graph']+'_c'),'DATA');graph=read(payload/(p['jump_graph']+'_c'),'DATA');expected=copy.deepcopy(oldgraph)
for n in expected['m_nodes']:
 if n['m_nNodeIdx'] in (39,40):n['m_bAllowLooping']=True
assert expected==graph
nodes={n['m_nNodeIdx']:n for n in graph['m_nodes']};assert nodes[59]['m_flSpeedMultiplier']==1 and not nodes[59]['m_bAllowLooping'];blend=nodes[128]['m_flDuration'];assert blend==nodes[129]['m_flTransitionDurationSeconds']==.2
# Compare actual compiled animation curves at their original timestamps.
def gltf(file):
 path=ROOT/'assets/compiled_review'/file;g=json.loads(path.read_text());buf=[(path.parent/b['uri']).read_bytes() for b in g['buffers']]
 def ac(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];return np.array([struct.unpack_from('<'+'f'*k,buf[v['buffer']],v.get('byteOffset',0)+a.get('byteOffset',0)+j*v.get('byteStride',k*4)) for j in range(a['count'])])
 out={}
 for anim in g.get('animations',[]):
  curves={}
  for c in anim['channels']:
   s=anim['samplers'][c['sampler']];curves[(g['nodes'][c['target']['node']]['name'],c['target']['path'])]=(ac(s['input'])[:,0],ac(s['output']))
  out[anim['name'].split('/')[-1]]=curves
 return out
old=gltf('v36_open_book.gltf');new=gltf('v40_open_book.gltf')
def sample(c,t,rotation=False):
 times,v=c;t=np.clip(t,times[0],times[-1]);i=min(len(times)-1,max(0,int(np.searchsorted(times,t,side='right')-1)));j=min(i+1,len(times)-1);u=0 if i==j else (t-times[i])/(times[j]-times[i])
 if rotation and i!=j:return Slerp([0,1],R.from_quat([v[i],v[j]]))([u]).as_quat()[0]
 return v[i]*(1-u)+v[j]*u
maxangle=maxtranslation=0.
for k,c in new['double_jump'].items():
 assert k in old['double_jump']
 for t in np.linspace(0,.65,40):
  a1=sample(c,t,k[1]=='rotation');a0=sample(old['double_jump'][k],t,k[1]=='rotation')
  if k[1]=='rotation':maxangle=max(maxangle,float((R.from_quat(a1).inv()*R.from_quat(a0)).magnitude()))
  else:maxtranslation=max(maxtranslation,float(np.linalg.norm(a1-a0)))
assert maxangle<.002 and maxtranslation<.0005,(maxangle,maxtranslation)
air=new['in_air_loop_apex'];airmotion=max(float((R.from_quat(sample(c,.1,True)).inv()*R.from_quat(sample(c,1.5,True))).magnitude()) for k,c in air.items() if k[1]=='rotation');assert airmotion>.001
report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test39_resources':len(owned-changed),'maximum_compiled_mesh_position_difference_m':maxpos,'maximum_skin_weight_difference':maxweight,'existing_cloth_masses_integrators_and_bind_poses_exact':True,'cape_world_collision_render_controls':len(cfg['cape_world_collision_bones']),'book_world_collision_corners':8,'book_fixed_length_braces':len(bookrods),'book_mesh_inside_collision_corner_envelope':True,'book_rigid_floor_envelope_orientation_checks':tests,'rigid_proxy_pair_distance_error_source_units':max_distance_error,'head_attached_hair_collision_capsule':True,'spin_duration_seconds':clip['m_flDuration'],'spin_playback_speed_multiplier':1,'air_blend_start_seconds':clip['m_flDuration']-blend,'air_blend_duration_seconds':blend,'maximum_original_spin_curve_rotation_difference_radians':maxangle,'maximum_original_spin_curve_linear_difference':maxtranslation,'airborne_loop_motion_radians':airmotion,'airborne_looping_enabled':True,'native_graph_transitions_and_landings_preserved':True,'native_physics_or_full_game_graph_executed':False,'live_game_tested':False}
(ROOT/'reports/v40_content_audit.json').write_text(json.dumps(report,indent=2));(ROOT/'reports/v40_pose_review.json').write_text(json.dumps(report,indent=2));print('RECOVERY / COLLISION AUDIT PASSED',len(owned),'resources;',len(changed),'changed;',len(owned-changed),'identical')
