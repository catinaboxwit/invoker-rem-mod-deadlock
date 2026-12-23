"""Verify Quas colors/blending and narrow changes to the working reading rig."""
import json,copy,math
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from v23_native import dm,channels,R
p=json.loads((ROOT/'config/runtime_v28_plan.json').read_text());prior=json.loads((ROOT/'config/runtime_v27_plan.json').read_text());BASE=ROOT/p['base'];PAYLOAD=ROOT/'staging/v28_compiled';GAME=Path(p['game']);CONTENT=Path(p['content']);model=p['hero_model']+'_c';o=read(BASE/model,'DATA');n=read(PAYLOAD/model,'DATA');a=parse_kv3(o['m_modelInfo']['m_keyValueText']);b=parse_kv3(n['m_modelInfo']['m_keyValueText']);oc=next(c for c in a['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27');nc=next(c for c in b['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27');poseconfig=json.loads((ROOT/'config/v28_reading_pose.json').read_text());lift=np.array(poseconfig['book_lift_pillow_local_m'])/.0254
for old,new in zip(oc['m_inputList'],nc['m_inputList']):
 assert old['m_inputValue']==new['m_inputValue'];u=max(0,min(1,(old['m_inputValue'][2]-40)/8));u=u*u*(3-2*u)
 for x,y in zip(old['m_outputTransformList'],new['m_outputTransformList']):assert np.max(abs(np.array(y[:3])-np.array(x[:3])-lift*u))<1e-4 and x[3:]==y[3:]
norm=copy.deepcopy(b);next(c for c in norm['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27')['m_inputList']=oc['m_inputList'];assert norm==a
nd=copy.deepcopy(n);nd['m_modelInfo']['m_keyValueText']=o['m_modelInfo']['m_keyValueText'];assert nd==o
for (tag,x),(tag2,y) in zip(blocks((BASE/model).read_bytes())[1],blocks((PAYLOAD/model).read_bytes())[1]):
 assert tag==tag2
 if tag not in (b'DATA',b'RED2'):assert x==y,tag
assert read(BASE/model,'PHYS')==read(PAYLOAD/model,'PHYS')
clip_checks=[]
for row,oldrow in zip(p['clips'],prior['clips']):
 od=read(BASE/(row['override']+'_c'),'DATA');nd=read(PAYLOAD/(row['override']+'_c'),'DATA')
 for k in ('m_nNumFrames','m_flDuration','m_bIsAdditive','m_skeleton','m_syncTrack','m_rootMotion','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):assert od[k]==nd[k],k
 sc=channels(dm.load(str(Path(prior['content'])/oldrow['dmx'])));cc=channels(dm.load(str(CONTENT/row['dmx'])));assert set(sc)==set(cc)
 for key in sc:
  if key!=('head','orientation'):assert str(sc[key]['log']['layers'][0])==str(cc[key]['log']['layers'][0]),key
 q=np.array([list(v) for v in cc[('head','orientation')]['log']['layers'][0]['values']]);assert np.max(abs(np.linalg.norm(q,axis=1)-1))<1e-5;clip_checks.append(row['name'])
def literal(value,default):return value.get('m_flLiteralValue',default) if isinstance(value,dict) else default if value is None else value
renderer_count=0
for path in p['particle_sources']:
 old=read(BASE/(path+'_c'),'DATA');new=read(PAYLOAD/(path+'_c'),'DATA');assert len(old.get('m_Renderers',[]))==len(new.get('m_Renderers',[]))
 for key in set(old)|set(new):
  if key not in ('m_Renderers','m_ConstantColor'):assert old.get(key)==new.get(key),(path,key)
 for x,y in zip(old.get('m_Renderers',[]),new.get('m_Renderers',[])):
  if y['_class'] not in ('C_OP_RenderSprites','C_OP_RenderRopes','C_OP_RenderTrails'):
   assert x==y;continue
  assert y['m_nOutputBlendMode']=='PARTICLE_OUTPUT_BLEND_MODE_ADD';assert y['m_flSelfIllumAmount']['m_flLiteralValue']==1 and literal(y.get('m_flDiffuseAmount'),0)==0;assert y['m_vecColorScale']['m_vLiteralValue']==[1,1,1];assert not y.get('m_bTintByGlobalLight',False) and not y.get('m_bTintByFOW',False);assert x['m_vecTexturesInput']==y['m_vecTexturesInput'];assert literal(x.get('m_flRadiusScale'),1)==literal(y.get('m_flRadiusScale'),1);assert literal(x.get('m_flOverbrightFactor'),1)==literal(y.get('m_flOverbrightFactor'),1);renderer_count+=1
owned={f.relative_to(PAYLOAD).as_posix() for f in PAYLOAD.rglob('*') if f.is_file()};base={f.relative_to(BASE).as_posix() for f in BASE.rglob('*') if f.is_file()};assert owned==base and len(owned)==2158;changed={name for name in owned if (PAYLOAD/name).read_bytes()!=(BASE/name).read_bytes()};expected={model}|{r['override']+'_c' for r in p['clips']}|{r+'_c' for r in p['particle_sources']};assert changed<=expected and {model}|{r['override']+'_c' for r in p['clips']}<=changed
for name in changed:assert (PAYLOAD/name).read_bytes()==(GAME/name).read_bytes()
review=json.loads((ROOT/'reports/v28_pose_review.json').read_text());assert review['passed'];assert review['reading_pose']['minimum_hand_below_page_center_plane_m']>.005 and review['reading_pose']['maximum_head_downward_pitch_degrees']<=20.5
report={'passed':True,'compiled_resources':len(owned),'unchanged_test27_resources':len(owned-changed),'changed_or_added_resources':sorted(changed),'book_lift_world_m':poseconfig['book_lift_world_m'],'skeletal_rig_skin_and_opening_timing_preserved':True,'head_orientation_only_changes_in_two_clips':clip_checks,'unchanged_cloth_physics_geometry_sampling_graphs_voices_orbs_and_helper':True,'projectile_renderers_verified_additive_self_lit':renderer_count,'all_original_persona_color_initializers_gradients_and_textures_preserved':True,'native_projectile_tracker_and_gameplay_data_not_overridden':True,'hand_page_clearance_m':review['reading_pose']['minimum_hand_below_page_center_plane_m'],'maximum_head_downward_pitch_degrees':review['reading_pose']['maximum_head_downward_pitch_degrees'],'live_game_tested':False};(ROOT/'reports/v28_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT AUDIT PASSED;',len(changed),'changed resources;',renderer_count,'self-lit additive renderers')
