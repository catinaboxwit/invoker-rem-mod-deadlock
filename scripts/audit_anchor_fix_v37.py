"""Audit immutable hero contracts and explicit native CP publication links."""
import copy,json,math
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
p=json.loads((ROOT/'config/runtime_v37_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/'staging/v37_compiled';name=p['hero_model']+'_c';old=read(base/name,'DATA');new=read(payload/name,'DATA');a=copy.deepcopy(old);b=copy.deepcopy(new);om=parse_kv3(a['m_modelInfo'].pop('m_keyValueText'));nm=parse_kv3(b['m_modelInfo'].pop('m_keyValueText'));assert a==b
op=om.pop('particles_list');np_=nm.pop('particles_list');expected=copy.deepcopy(op);expected[0]['attachment_point']='iv_orb_cluster22';assert expected==np_ and om==nm
for tag in (b'MVTX',b'MIDX',b'MDAT',b'PHYS',b'CTRL'):
 assert [d for t,d in blocks((base/name).read_bytes())[1] if t==tag]==[d for t,d in blocks((payload/name).read_bytes())[1] if t==tag],tag
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==previous
changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={n+'_c' for n in p['seeds']}
fx={n:read(payload/(n+'_c'),'DATA') for n in p['seeds'] if n.endswith('.vpcf')};root='particles/invoker_rem/hand22/hand_orbit.vpcf';fbase='particles/invoker_rem/reading36/';paths=[root]+[fbase+f'guide_{i}.vpcf' for i in range(1,5)]+[fbase+'layout.vpcf'];allids=[v['m_nGroupID'] for v in fx.values()];assert len(set(allids))==len(allids)
for parent,child in zip(paths,paths[1:]):assert fx[parent]['m_Children']==[{'m_ChildRef':child}]
for n,d in fx.items():
 assert all(o['_class']!='C_OP_SetControlPointsToParticle' for o in d.get('m_Operators',[])),n
 for o in d.get('m_PreEmissionOperators',[])+d.get('m_Operators',[]):
  if o['_class'] in ('C_OP_SetParentControlPointsToChildCP','C_OP_SetChildControlPoints'):
   selected=[c['m_ChildRef'] for c in d.get('m_Children',[]) if fx[c['m_ChildRef']]['m_nGroupID']==o['m_nChildGroupID']];assert len(selected)==1,(n,o,selected)
def forwards(parent,child,source,dest,orientation=False):
 return any(o['_class']=='C_OP_SetParentControlPointsToChildCP' and o.get('m_nFirstSourcePoint',0)==source and o.get('m_nChildControlPoint',0)==dest and o['m_nChildGroupID']==fx[child]['m_nGroupID'] and bool(o.get('m_bSetOrientation',False))==orientation for o in fx[parent].get('m_PreEmissionOperators',[]))
assert forwards(root,paths[1],0,10)
for i,cp in ((1,11),(2,12),(3,13),(4,16)):
 d=fx[paths[i]];o=next(o for o in d['m_Operators'] if o['_class']=='C_OP_SetChildControlPoints');assert o['m_nFirstControlPoint']==cp;assert d['m_Initializers'][0]['m_nDesiredHitbox']['m_flLiteralValue']==i
 for inherited in [10]+list(range(11,cp if i<4 else 14)):assert forwards(paths[i],paths[i+1],inherited,inherited)
for c in fx[paths[-1]]['m_Children']:
 child=c['m_ChildRef'];assert forwards(paths[-1],child,4,4,True) and forwards(paths[-1],child,15,15)
for n,d in fx.items():
 if n in paths:continue
 for c in d.get('m_Children',[]):assert forwards(n,c['m_ChildRef'],3,3) and forwards(n,c['m_ChildRef'],15,15)
 # Scale/idle/visual math is unchanged; only forwarding/group IDs may differ.
 before=read(base/(n+'_c'),'DATA');after=copy.deepcopy(d)
 if n.endswith('_orbit.vpcf'):
  oldop=before['m_PreEmissionOperators'][0];newop=after['m_PreEmissionOperators'][0];assert 'm_transformInput' not in oldop
  assert newop['m_transformInput']=={'m_nType':'PT_TYPE_CONTROL_POINT','m_nControlPoint':4,'m_bUseOrientation':True},('Orbit transform lost in compiler',n)
  newop.pop('m_transformInput')
 for x in (before,after):
  x.pop('m_nGroupID',None);ops=[o for o in x.get('m_PreEmissionOperators',[]) if o['_class']!='C_OP_SetParentControlPointsToChildCP'];x.pop('m_PreEmissionOperators',None)
  if ops:x['m_PreEmissionOperators']=ops
 assert before==after,('Unexpected visual change',n)
# Decode compiled FX for the strict, no-implicit-inheritance data-flow test.
(ROOT/'reports/v37_compiled_fx.json').write_text(json.dumps(fx,indent=2))
report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test36_resources':len(owned-changed),'hero_only_change_is_restoring_particle_hook_to_hand':True,'all_hero_mesh_buffers_skeleton_constraints_attachments_hitboxes_and_PHYS_identical':True,'all_animation_graph_audio_voice_helper_projectile_octarine_and_book_assets_unchanged':True,'test36_compiler_dropped_orbit_transform_confirmed':True,'all_three_compiled_orbits_use_live_CP4_position_and_rotation':True,'no_sibling_or_root_CP_writes':True,'all_explicit_CP_exports_select_one_valid_child_group':True,'orb_idle_scale_and_FX_visual_settings_unchanged':True,'live_game_tested':False};(ROOT/'reports/v37_content_audit.json').write_text(json.dumps(report,indent=2));print('ANCHOR CONTENT PASSED',len(owned),'resources;',len(changed),'changed;',len(owned-changed),'identical')
