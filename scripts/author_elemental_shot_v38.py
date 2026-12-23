"""Port actual Persona ALL visuals with bounded, separate travel/hit lifecycles."""
import copy,json,re,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from audit_installed_animation import entries,read_entry
old=json.loads((ROOT/'config/runtime_v37_plan.json').read_text());p=copy.deepcopy(old);p.update(version='0.1.0-runtime-test.38-elemental-shot-cleanup',base='staging/v37_compiled',content=str(ROOT.parent/'tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_shot38'),game=str(ROOT.parent/'tools/Reduced_CSDK_13/game/citadel_addons/invoker_rem_shot38'));content=Path(p['content']);game=Path(p['game']);shutil.copytree(ROOT/p['base'],game,dirs_exist_ok=True)
source=ROOT/'assets/v38_reference/dota';prefix='particles/units/heroes/hero_invoker_kid/invoker_kid_base_attack_all';custom='particles/invoker_rem/elemental38/all';header=(source/(prefix+'.vpcf')).read_text().splitlines()[0];base_scale=.35;impact_ratio=.6;duration=.5;travel_life_cap=.75;particles={};imports={};sources={};changes=[]
games={'dota':Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk'),'deadlock':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')};indexes={g:entries(v) for g,v in games.items()};fallback={'materials/particles/light_flare/light_glow_01.vtex':'materials/particle/particle_flares/aircraft_white_v3.vtex','materials/particles/light_flare/light_flare_1.vtex':'materials/particle/particle_flares/particle_flare_006_white.vtex'}
def literal(value):return {'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':float(value)}
def write(name,data):
 out=content/name;out.parent.mkdir(parents=True,exist_ok=True);text=serialize(data);text=re.sub(r'"((?:particles|materials)/[^"\n]+\.(?:vpcf|vtex))"',r'resource:"\1"',text);out.write_text(header+'\n'+text+'\n')
def texture(name):
 resolved=fallback.get(name,name)
 if resolved in imports:return imports[resolved]['target']
 tag=next((g for g in ('dota','deadlock') if resolved+'_c' in indexes[g]),None);assert tag,name;target='materials/invoker_rem/elemental38/'+resolved.removeprefix('materials/');data=read_entry(games[tag],indexes[tag][resolved+'_c']);out=game/(target+'_c');out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data);imports[resolved]={'source_game':tag,'source':resolved,'target':target};return target
def scale_float(value,factor):
 if isinstance(value,(int,float)):return value*factor
 if isinstance(value,dict):
  value=copy.deepcopy(value)
  for key in ('m_flLiteralValue','m_flRandomMin','m_flRandomMax','m_flOutput0','m_flOutput1'):
   if key in value:value[key]*=factor
  return value
 return value
def import_particle(name,mode):
 key=(name,mode)
 if key in particles:return particles[key]
 suffix=name.removeprefix(prefix).removesuffix('.vpcf');target=custom+suffix+('_impact' if mode=='impact' else '')+'.vpcf';particles[key]=target;data=parse_kv3((source/name).read_text());before=copy.deepcopy(data);sources[target]=name;scale=base_scale*(impact_ratio if mode=='impact' else 1.);cp=0 if mode=='impact' else 3
 data['m_flConstantRadius']=data.get('m_flConstantRadius',5.)*scale;data['m_flAggregateRadius']=0.;data.pop('m_nInitialParticles',None);data['m_controlPointConfigurations']=[{'m_name':'preview'}]
 for row in walk(data):
  cls=row.get('_class','')
  for key in ('m_fRadiusMin','m_fRadiusMax','m_flRadiusMin','m_flRadiusMax'):
   if key in row:row[key]=scale_float(row[key],scale)
  if cls=='C_INIT_InitFloat':
   field=row.get('m_nOutputField',3)
   if field==3:row['m_InputValue']=scale_float(row['m_InputValue'],scale)
   elif field==1:
    cap=travel_life_cap if mode=='travel' else 1.
    for key2 in ('m_flLiteralValue','m_flRandomMin','m_flRandomMax'):
     if key2 in row['m_InputValue']:row['m_InputValue'][key2]=min(cap,row['m_InputValue'][key2])
  if cls in ('C_INIT_InitialVelocityNoise','C_INIT_VelocityRandom'):
   for key in ('m_vecOutputMin','m_vecOutputMax','m_LocalCoordinateSystemSpeedMin','m_LocalCoordinateSystemSpeedMax'):
    if key in row:row[key]=[v*scale for v in row[key]]
  if cls.startswith('C_INIT_CreateWithin') or cls=='C_OP_PositionLock':
   row['m_nControlPointNumber']=cp
   # Retain legacy selectors so CSDK's transform upgrade cannot reset them.
   if cls=='C_INIT_CreateWithinSphereTransform':row['_class']='C_INIT_CreateWithinSphere'
   row.pop('m_TransformInput',None);row.pop('m_transformInput',None)
  if mode=='impact':
   for key in ('m_nControlPointNumber','m_nCP'):
    if key in row:row[key]=0
   if row.get('m_nType') in ('PF_TYPE_CP_COMPONENT','PF_TYPE_CONTROL_POINT_COMPONENT','PVEC_TYPE_CP_VALUE','PVEC_TYPE_CP_RELATIVE_POSITION'):row['m_nControlPoint']=0
  if cls=='C_OP_ContinuousEmitter':row['m_flEmissionDuration']=duration
  for key,value in list(row.items()):
   if isinstance(value,str) and value.startswith('materials/') and value.endswith('.vtex'):row[key]=texture(value)
 if mode=='travel':data['m_flConstantLifespan']=min(travel_life_cap,data.get('m_flConstantLifespan',1.))
 for renderer in data.get('m_Renderers',[]):
  if renderer['_class'] in ('C_OP_RenderSprites','C_OP_RenderRopes','C_OP_RenderTrails'):
   renderer.update(m_nOutputBlendMode='PARTICLE_OUTPUT_BLEND_MODE_ADD',m_vecColorScale={'m_nType':'PVEC_TYPE_LITERAL','m_vLiteralValue':[1.,1.,1.]},m_nColorBlendType='PARTICLE_COLOR_BLEND_MULTIPLY',m_bTintByGlobalLight=False,m_flSelfIllumAmount=literal(1),m_flDiffuseAmount=literal(0),m_flDesaturation=literal(0))
   for field,default in [('m_flOverbrightFactor',1.),('m_flRadiusScale',1.),('m_flAlphaScale',1.)]:
    if not isinstance(renderer.get(field),dict):renderer[field]=literal(renderer.get(field,default))
  if mode=='impact' and renderer['_class']=='C_OP_RenderDeferredLight':renderer['m_flAlphaScale']=scale_float(renderer.get('m_flAlphaScale',1.),impact_ratio)
 if mode=='travel' and suffix in ('_glow','_glow_b'):
  data['m_Emitters'].append({'_class':'C_OP_InstantaneousEmitter','m_nParticlesToEmit':literal(1.),'m_flStartTime':0.})
 # An unconditional finite-lifetime decay makes cleanup independent of host
 # endcap timing, even on pooled/reused tracer instances.
 if not any(o['_class']=='C_OP_Decay' for o in data.get('m_Operators',[])):data.setdefault('m_Operators',[]).insert(0,{'_class':'C_OP_Decay'})
 for child in data.get('m_Children',[]):
  assert not child.get('m_bEndCap',False);child['m_ChildRef']=import_particle(child['m_ChildRef'],mode)
 write(target,data);changes.append({'target':target,'source':name,'mode':mode,'dimension_scale_from_dota':scale,'impact_relative_size':impact_ratio if mode=='impact' else None,'finite_emission_seconds':duration if mode=='travel' else None,'particle_lifetime_cap_seconds':travel_life_cap if mode=='travel' else 1.,'original_max_particles':before.get('m_nMaxParticles',1000)});return target
travel={suffix:import_particle(prefix+suffix+'.vpcf','travel') for suffix in ('_glow','_glow_b','_shimmer','_electric','_trail','_flakes_c','_sparks','_steam','_embers')};impact=import_particle(prefix+'_explode.vpcf','impact')
adapters={'particles/weapon_fx/familiar/familiar_tracer_bullet.vpcf':[travel[s] for s in ('_glow','_glow_b','_shimmer','_electric')],'particles/weapon_fx/familiar/familiar_tracer_trail.vpcf':[travel[s] for s in ('_trail','_flakes_c','_sparks')],'particles/weapon_fx/familiar/familiar_tracer_smoke.vpcf':[travel[s] for s in ('_steam','_embers')]}
for path,children in adapters.items():write(path,{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':0,'m_Children':[{'m_ChildRef':c} for c in children]})
hit='particles/weapon_fx/familiar/familiar_tracer_impact.vpcf';write(hit,{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':0,'m_flAggregateRadius':0.,'m_Children':[{'m_ChildRef':impact}]})
p['seeds']=[r['target'] for r in changes]+list(adapters)+[hit];p['particle_sources']=p['seeds'];p['imported_compiled_resources']=[r['target']+'_c' for r in imports.values()];p['clips']=[];p['native_patches']=[]
(ROOT/'config/runtime_v38_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v38_elemental_shot.json').write_text(json.dumps({'dota_source':prefix+'.vpcf','source_uses_all_three_elements':True,'base_visual_fit':base_scale,'hit_effect_linear_size_ratio':impact_ratio,'hit_deferred_light_intensity_ratio':impact_ratio,'travel_emission_window_seconds':duration,'travel_max_particle_life_seconds':travel_life_cap,'travel_cleanup_upper_bound_seconds':duration+travel_life_cap,'no_initial_particles_outside_normal_CP_initialization':True,'travel_adapters':adapters,'impact_hook':hit,'impact_root':impact,'particle_changes':changes,'texture_imports':imports,'neutral_missing_texture_fallbacks':fallback,'native_tracker_left_stock':True,'no_dota_homing_parent_or_launch_flash':True,'no_gameplay_audio_model_or_animation_changes':True,'sustained_fire_native_game_test_pending':True},indent=2));print('AUTHORED',len(p['seeds']),'particle sources;',len(imports),'textures; travel TTL <=',duration+travel_life_cap)
