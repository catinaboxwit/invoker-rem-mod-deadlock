"""Adapt Persona Quas visuals onto Rem's native tracer, muzzle and impact hooks."""
import copy,json,re,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from audit_installed_animation import entries,read_entry
SDK=ROOT.parent/'tools/Reduced_CSDK_13';CONTENT=SDK/'content/citadel_addons/invoker_rem_quas17';GAME=SDK/'game/citadel_addons/invoker_rem_quas17'
REF=ROOT/'assets/v17_reference';BASE=ROOT/'staging/v16_compiled'
prefix='particles/units/heroes/hero_invoker_kid/invoker_kid_base_attack_quas'
custom='particles/invoker_rem/quas_attack/quas'
TRACK='particles/weapon_fx/familiar/familiar_tracer_track.vpcf'
MUZZLE='particles/weapon_fx/familiar/familiar_muzzle_flash.vpcf'
IMPACT='particles/weapon_fx/familiar/familiar_tracer_impact.vpcf'
header=(REF/'dota'/(prefix+'.vpcf')).read_text().splitlines()[0]
scale=.35
source_paths={'dota':Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk'),
              'deadlock':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')}
indices={k:entries(p) for k,p in source_paths.items()}
textures={};particles={};originals={};fallbacks={
 'materials/particles/light_flare/light_glow_01.vtex':'materials/particle/particle_flares/aircraft_blue.vtex',
 'materials/particles/light_flare/light_flare_1.vtex':'materials/particle/particle_flares/aircraft_blue2.vtex'}
def write(name,doc):
 path=CONTENT/name;path.parent.mkdir(parents=True,exist_ok=True)
 text=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',serialize(doc))
 path.write_text(header+'\n'+text+'\n')
def texture(name):
 resolved=fallbacks.get(name,name)
 if resolved in textures:return textures[resolved]['target']
 target='materials/invoker_rem/quas_attack/'+resolved.removeprefix('materials/')
 tag='dota' if resolved+'_c' in indices['dota'] else 'deadlock'
 assert resolved+'_c' in indices[tag],resolved
 data=read_entry(source_paths[tag],indices[tag][resolved+'_c'])
 for root in (GAME,ROOT/'staging/v17_imported_textures'):
  path=root/(target+'_c');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
 textures[resolved]={'target':target,'source_game':tag,'source':resolved}
 return target
def dimension_adjust(doc):
 # Keep colors, animation sequences, blend modes and lifetimes from the
 # Persona art. Fit lengths/radii to Rem's existing small projectile.
 doc['m_flConstantRadius']=doc.get('m_flConstantRadius',5.)*scale
 for row in walk(doc):
  for key in ('m_fRadiusMax','m_fRadiusMin','m_flRadiusMin','m_flRadiusMax'):
   if isinstance(row.get(key),(int,float)):row[key]*=scale
  if row.get('_class')=='C_INIT_InitFloat' and row.get('m_nOutputField',3)==3:
   f=row['m_InputValue']
   for key in ('m_flLiteralValue','m_flRandomMin','m_flRandomMax'):
    if key in f:f[key]*=scale
  if row.get('_class')=='C_INIT_InitialVelocityNoise':
   for key in ('m_vecOutputMax','m_vecOutputMin'):
    if key in row:row[key]=[v*scale for v in row[key]]
def import_particle(name,mode):
 key=(name,mode)
 if key in particles:return particles[key]
 suffix=name.removeprefix(prefix).removesuffix('.vpcf')
 target=custom+suffix+('_'+mode if mode!='travel' else '')+'.vpcf';particles[key]=target
 doc=parse_kv3((REF/'dota'/name).read_text());originals[target]=copy.deepcopy(doc)
 dimension_adjust(doc)
 # Travel children consume CP3 published by the stock tracker. Muzzle and
 # impact callbacks originate at CP0, so their spawn/lock CPs are remapped.
 if mode!='travel':
  for row in walk(doc):
   for k in ('m_nControlPointNumber','m_nCP'):
    if k in row:row[k]=0
   if row.get('m_nType') in ('PF_TYPE_CP_COMPONENT','PVEC_TYPE_CP_VALUE','PVEC_TYPE_CP_RELATIVE_POSITION'):
    row['m_nControlPoint']=0
 for row in walk(doc):
  for k,v in list(row.items()):
   if isinstance(v,str) and v.startswith('materials/') and v.endswith('.vtex'):row[k]='RES:'+texture(v)
 for child in doc.get('m_Children',[]):child['m_ChildRef']='RES:'+import_particle(child['m_ChildRef'],mode)
 doc['m_controlPointConfigurations']=[{'m_name':'preview'}]
 write(target,doc);return target

travel_names=['_trail','_smoke','_steam','_shimmer','_glow','_flakes_c','_flakes']
travel=[import_particle(prefix+s+'.vpcf','travel') for s in travel_names]
# CSDK 13 drops the live game's newer PositionLock transform-input field.
# Keep that native compiled tracker entirely stock and replace only the
# three existing cosmetic child collections that consume its published CP3.
adapters={
 'particles/weapon_fx/familiar/familiar_tracer_bullet.vpcf':[travel[4],travel[3]],
 'particles/weapon_fx/familiar/familiar_tracer_trail.vpcf':[travel[0],travel[5]],
 'particles/weapon_fx/familiar/familiar_tracer_smoke.vpcf':[travel[1],travel[2],travel[6]]}
for path,children in adapters.items():
 write(path,{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':0,
             'm_Children':[{'m_ChildRef':'RES:'+c} for c in children]})
for path,source,mode in [(MUZZLE,prefix+'_launch_flakes.vpcf','muzzle'),(IMPACT,prefix+'_explode.vpcf','impact')]:
 doc=parse_kv3((REF/'deadlock'/path).read_text())
 doc['m_Children']=[{'m_ChildRef':'RES:'+import_particle(source,mode)}]
 doc['m_Renderers']=[];doc.pop('m_Operators',None);doc.pop('m_Emitters',None);doc.pop('m_Initializers',None)
 write(path,doc)
plan={'version':'0.1.0-runtime-test.17-quas-projectile','content':str(CONTENT),'game':str(GAME),
 'base':'staging/v16_compiled','projectile_track':TRACK,'tracer_visual_adapters':adapters,'muzzle':MUZZLE,'impact':IMPACT,
 'custom_particles':sorted(particles.values()),'texture_imports':textures,'missing_source_texture_substitutions':fallbacks,
 'visual_length_scale':scale,'motion_parent_preserved_except_children':True,
 'source_projectile':prefix+'.vpcf','stock_primary_ability':'ability_familiar_primary_weapon_bubblegun',
 'no_gameplay_data_overrides':True,'animation_changes_from_v16':False,'live_tested':False}
(ROOT/'config/runtime_v17_plan.json').write_text(json.dumps(plan,indent=2))
print('PREPARED',len(particles),'Quas particles,',len(textures),'namespaced textures; 5 visual hooks; stock tracker excluded')
