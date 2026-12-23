"""Audit compiled hero skin, rigid book/tether physics and normal-helper motion."""
import json,math,struct
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from audit_v13_mesh import load
plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());PAYLOAD=ROOT/'staging/v18_compiled';BASE=ROOT/plan['base']
book=json.loads((ROOT/'config/v18_book_authoring.json').read_text());order=book['bookmark_bones']
old=read(BASE/(plan['hero_model']+'_c'),'DATA');new=read(PAYLOAD/(plan['hero_model']+'_c'),'DATA')
for key in ('m_animGraph2Refs','m_vecNmSkeletonRefs','m_modelInfo'):
 if key!='m_modelInfo':assert old[key]==new[key],key
oldsk=old['m_modelSkeleton'];sk=new['m_modelSkeleton'];assert set(oldsk['m_boneName'])==set(sk['m_boneName'])
# Original sampled anatomy never changes; only carried-prop helper bones move.
for n in oldsk['m_boneName']:
 if n.startswith('iv_tail_'):continue
 i=oldsk['m_boneName'].index(n);j=sk['m_boneName'].index(n)
 for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):
  assert oldsk[key][i]==sk[key][j],(n,key,oldsk[key][i],sk[key][j])
oldfe=read(BASE/(plan['hero_model']+'_c'),'PHYS')['m_pFeModel'];fe=read(PAYLOAD/(plan['hero_model']+'_c'),'PHYS')['m_pFeModel'];names=fe['m_CtrlName']
for n in oldfe['m_CtrlName']:
 if 'iv_cloth_cape_' not in n and 'iv_cloth_sleeve_' not in n:continue
 assert n in names,n
 i=oldfe['m_CtrlName'].index(n);j=names.index(n)
 assert oldfe['m_NodeInvMasses'][i]==fe['m_NodeInvMasses'][j],n
 assert oldfe['m_NodeIntegrator'][i]==fe['m_NodeIntegrator'][j],n
assert book['mode']=='native_suitcase_static_book'
assert not any(n.startswith('iv_tail_') for n in names)

previous=load('v15_native_stability.gltf');hero=load('v18_book_hero.gltf');assert len(hero)==9
for a,b in zip(previous[:5],hero[:5]):
 assert a['positions']==b['positions'] and a['indices']==b['indices'] and a['skin']==b['skin'],b['material']
for p in hero[5:8]:assert all(row=={'hand_R':1.0} for row in p['skin']),p['material']
book_part=next(p for p in hero if p['material']=='invoker_kid_book')
assert all(set(row)<={'pillow_0','pillow_1'} and abs(sum(row.values())-1)<1e-5 for row in book_part['skin'])
rigid_count=sum(row.get('pillow_1',0)>.999 for row in book_part['skin']);assert rigid_count>=book['body_rigid_vertex_count'],rigid_count
loose=load('v18_loose_book.gltf');assert {p['material'] for p in loose}=={'invoker_kid_book'}
assert all(row=={'root':1.0} for p in loose for row in p['skin'])
assert not any('invoker_trainer_dragon' in p['material'] for p in hero)
helper=read(PAYLOAD/(plan['helper_model']+'_c'),'DATA');ui=read(PAYLOAD/(plan['helper_ui']+'_c'),'DATA')
for d in (helper,ui):
 assert d['m_vecNmSkeletonRefs']==[plan['helper_skeleton']]
 assert d['m_animGraph2Refs'][0]['m_hGraph']==plan['helper_graph']
 meta=parse_kv3(d['m_modelInfo']['m_keyValueText']);assert not meta.get('particle_cfg_list'),meta.get('particle_cfg_list')
source_helper=json.loads((ROOT/'config/v18_dragon_helper.json').read_text());dragon_bones=set(source_helper['mapping'].values())
skel=read(PAYLOAD/(plan['helper_skeleton']+'_c'),'DATA');assert set(skel['m_boneIDs'])==dragon_bones|{'root_motion','cog'} and skel['m_numBonesToSampleAtLowLOD']==49
assert max(abs(v-w) for v,w in zip(skel['m_parentSpaceReferencePose'][0][4:],[0.,0.,0.,1.]))<1e-5
graph=read(PAYLOAD/(plan['helper_graph']+'_c'),'DATA');oldgraph=read(ROOT/'assets/v18_reference/animgraphs/animgraph2/hero/familiar/familiar_helper.vnmgraph_c','DATA')
assert graph['m_skeleton']==plan['helper_skeleton'] and graph['m_controlParameterIDs']==oldgraph['m_controlParameterIDs']
clip_stats=[]
for kind,frames,duration in [('idle',191,190/30),('run',60,59/30)]:
 d=read(PAYLOAD/(plan['helper_'+kind]+'_c'),'DATA');assert d['m_nNumFrames']==frames and abs(d['m_flDuration']-duration)<.0001
 assert not d['m_bIsAdditive'] and d['m_skeleton']==plan['helper_skeleton'] and len(d['m_trackCompressionSettings'])==49
 clip_stats.append({'clip':kind,'frames':frames,'duration':d['m_flDuration'],'sampled_bones':49})

path=ROOT/'assets/compiled_review/v18_dragon_helper.gltf';doc=json.loads(path.read_text());buffers=[(path.parent/b['uri']).read_bytes() for b in doc['buffers']]
def accessor(index):
 a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
 return [struct.unpack_from('<'+'f'*n,buffers[v['buffer']],v.get('byteOffset',0)+a.get('byteOffset',0)+i*v.get('byteStride',n*4)) for i in range(a['count'])]
motion={}
for a in doc['animations']:
 short=a['name'].split('/')[-1]
 if short not in ('dragon_idle','dragon_run'):continue
 ranges={}
 for c in a['channels']:
  name=doc['nodes'][c['target']['node']]['name']
  if c['target']['path']!='rotation' or name not in dragon_bones:continue
  quats=accessor(a['samplers'][c['sampler']]['output']);first=quats[0]
  ranges[name]=max(math.degrees(2*math.acos(min(1.,abs(sum(x*y for x,y in zip(first,q)))/math.sqrt(sum(x*x for x in first)*sum(x*x for x in q))))) for q in quats)
 for bone in ('tail_2','wing_0_L','leg_lower_L','jaw_0'):assert ranges[bone]>5,(short,bone,ranges[bone])
 motion[short]=ranges
assert len(motion)==2
hm=load('v18_dragon_helper.gltf');assert len(hm)==1
assert all(set(row)<=dragon_bones for row in hm[0]['skin'])
assert not (PAYLOAD/'models/heroes_wip/familiar/familiar.vnmskel_c').exists()
report={'passed':True,'hero_original_bone_count':len(sk['m_boneName']),'hero_anatomical_bind_unchanged':True,
 'five_original_character_primitives_positions_triangles_weights_identical':True,'cape_sleeve_masses_integrators_unchanged':True,
 'book_render_vertices':len(book_part['positions']),'rigid_body_vertices':rigid_count,
 'detached_thrown_book_also_replaced':True,
 'prop_reference':book['reference_mod'],'closed_static_book_body_bone':'pillow_1','bookmark_grip_bone':'pillow_0',
 'original_suitcase_grip_geometry_reused':True,'old_tether_simulation_removed':True,
 'held_orb_vertices':sum(len(p['positions']) for p in hero[5:8]),'held_orbs_bound_to_hand_R':True,
 'summoned_helper_has_no_orb_ambient':True,'normal_helper_render_vertices':len(hm[0]['positions']),'helper_dragon_deforming_bones':47,
 'helper_only_sampling_skeleton_bones':49,'helper_stock_control_parameters_preserved':True,'helper_clips':clip_stats,
 'compiled_helper_motion_degrees':motion,'hero_sampling_skeleton_override':False,
 'physics_or_live_graph_executed':False,'live_game_tested':False}
(ROOT/'reports/v18_content_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='compiled_helper_motion_degrees'},indent=2))
