"""Validate actual compiled colors, motion bindings, cleanup and preservation."""
import json,math
from pathlib import Path
from runtime_common import ROOT,parse_kv3,walk
from inspect_secondary_motion import read
from audit_installed_animation import entries,read_entry
p=json.loads((ROOT/'config/runtime_v38_plan.json').read_text());cfg=json.loads((ROOT/'config/v38_elemental_shot.json').read_text());base=ROOT/p['base'];payload=ROOT/'staging/v38_compiled';owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert previous<=owned
changed={n for n in owned if n not in previous or (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={n+'_c' for n in p['seeds']}|set(p['imported_compiled_resources']);assert len(owned)==2273
assert all(n.endswith(('.vpcf_c','.vtex_c')) for n in changed)
native=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk');ni=entries(native)
for name in ('familiar_tracer','familiar_tracer_track'):
 path=f'particles/weapon_fx/familiar/{name}.vpcf_c';assert path not in owned;assert read_entry(native,ni[path])==(ROOT/'assets/v38_reference/deadlock'/path).read_bytes()
compiled={n:read(payload/(n+'_c'),'DATA') for n in p['seeds']};checks=[]
def number(d,default=0.):
 if isinstance(d,(int,float)):return float(d)
 assert d.get('m_nType','PF_TYPE_LITERAL')=='PF_TYPE_LITERAL',d
 return d.get('m_flLiteralValue',default)
for row in cfg['particle_changes']:
 path=row['target'];d=compiled[path];s=parse_kv3((ROOT/'assets/v38_reference/dota'/row['source']).read_text());mode=row['mode'];cp=3 if mode=='travel' else 0;assert any(o['_class']=='C_OP_Decay' for o in d['m_Operators']);assert not d.get('m_nInitialParticles',0);assert d.get('m_flAggregateRadius',0.)==0.
 life=d.get('m_flConstantLifespan',1.)
 for before,after in zip(s.get('m_Initializers',[]),d.get('m_Initializers',[])):
  if before['_class']=='C_INIT_RandomColor':assert before['m_ColorMin']==after['m_ColorMin'] and before['m_ColorMax']==after['m_ColorMax']
  if after['_class'].startswith('C_INIT_CreateWithin'):
   assert after.get('m_TransformInput',{}).get('m_nControlPoint',0)==cp,('Compiled position lost',path,after)
  if after['_class']=='C_INIT_InitFloat':
   field=after.get('m_nOutputField',3);value=after['m_InputValue']
   if field==1:life=max(value.get('m_flLiteralValue',0),value.get('m_flRandomMin',0),value.get('m_flRandomMax',0))
   if field==3:
    oldvalue=before['m_InputValue']
    for key in ('m_flLiteralValue','m_flRandomMin','m_flRandomMax'):
     if key in oldvalue:assert abs(value.get(key,0)-oldvalue[key]*row['dimension_scale_from_dota'])<1e-4,(path,key)
 for o in d['m_Operators']:
  if o['_class']=='C_OP_PositionLock':assert o.get('m_TransformInput',{}).get('m_nControlPoint',0)==cp
 assert 0<life<=row['particle_lifetime_cap_seconds']+1e-6,(path,life)
 if 'm_ConstantColor' in s:assert s['m_ConstantColor']==d.get('m_ConstantColor',[255,255,255,255])
 sourcefades=[o['m_ColorFade'] for o in s.get('m_Operators',[]) if o['_class']=='C_OP_ColorInterpolate'];fades=[o['m_ColorFade'] for o in d.get('m_Operators',[]) if o['_class']=='C_OP_ColorInterpolate'];assert sourcefades==fades
 for before,after in zip(s.get('m_Renderers',[]),d.get('m_Renderers',[])):
  assert before['_class']==after['_class']
  if before['_class']=='C_OP_RenderDeferredLight':assert abs(number(after.get('m_flAlphaScale',1))-number(before.get('m_flAlphaScale',1))*.6)<1e-5
  else:
   assert after['m_nOutputBlendMode']=='PARTICLE_OUTPUT_BLEND_MODE_ADD';assert number(after['m_flSelfIllumAmount'])==1. and number(after['m_flDiffuseAmount'])==0.
 if mode=='travel':
  for emitter in d['m_Emitters']:
   if emitter['_class']=='C_OP_ContinuousEmitter':assert abs(number(emitter['m_flEmissionDuration'])-.5)<1e-6
  assert not d.get('m_Children') and 'explode' not in path and 'launch' not in path
 else:assert all(e['_class']=='C_OP_InstantaneousEmitter' for e in d['m_Emitters'])
 checks.append({'path':path,'mode':mode,'maximum_particle_life':life,'actual_compiled_spawn_cp':cp,'source_colors_and_fades_preserved':True})
for name,children in cfg['travel_adapters'].items():
 d=compiled[name];assert [c['m_ChildRef'] for c in d['m_Children']]==children;assert all(not c.get('m_bEndCap',False) for c in d['m_Children'])
hit=compiled[cfg['impact_hook']];assert hit.get('m_flAggregateRadius',0.)==0.;assert hit['m_Children']==[{'m_ChildRef':cfg['impact_root']}]
def closure(path):
 result={path}
 for c in compiled[path].get('m_Children',[]):result|=closure(c['m_ChildRef'])
 return result
travelclosure=set().union(*(closure(n) for n in cfg['travel_adapters']));impactclosure=closure(cfg['impact_hook']);assert not travelclosure&impactclosure
assert not any('explode' in path or 'launch' in path for path in travelclosure);assert len([x for x in travelclosure if '/elemental38/' in x])==9
for entry in cfg['texture_imports'].values():
 path=entry['target']+'_c';pak=Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk') if entry['source_game']=='dota' else native;index=entries(pak);assert (payload/path).read_bytes()==read_entry(pak,index[entry['source']+'_c'])
# New build has no hand flash and preserves the tested model/orb anchor fix.
assert (payload/(p['hero_model']+'_c')).read_bytes()==(base/(p['hero_model']+'_c')).read_bytes()
flash=read(payload/'particles/weapon_fx/familiar/familiar_muzzle_flash.vpcf_c','DATA');assert not any(flash.get(k) for k in ('m_Children','m_Emitters','m_Renderers','m_Initializers','m_Operators'))
(ROOT/'reports/v38_compiled_particles.json').write_text(json.dumps(compiled,indent=2));report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test37_resources':len(owned-changed),'native_root_and_tracker_not_overridden_or_recompiled':True,'current_native_tracker_matches_extracted_snapshot':True,'no_model_animation_physics_audio_gameplay_or_orb_changes':True,'test37_orb_anchor_correction_inherited':True,'all_source_color_initializers_fades_and_textures_preserved':True,'all_travel_CPs_compile_as_CP3_and_all_hits_as_CP0':True,'no_launch_or_hit_children_in_travel_graph':True,'impact_root_not_spatially_aggregated':True,'impact_linear_size_ratio':.6,'impact_light_intensity_ratio':.6,'continuous_travel_emission_finite_seconds':.5,'all_particles_have_unconditional_decay':True,'maximum_travel_particle_life_seconds':.75,'compiled_particle_checks':checks,'native_sustained_fire_game_tested':False};(ROOT/'reports/v38_content_audit.json').write_text(json.dumps(report,indent=2));print('ELEMENTAL CONTENT PASSED',len(owned),'resources;',len(changed),'new/changed;',len(owned-changed),'identical')
