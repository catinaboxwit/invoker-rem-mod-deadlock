"""Independent animated hand orbit and namespaced Persona elemental effects."""
import copy,importlib.util,json,math,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT,parse_kv3,serialize,walk
from audit_installed_animation import entries,read_entry
plan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());CONTENT=Path(plan['content']);GAME=Path(plan['game']);REF=ROOT/'assets/v22_fx_reference';prefix='particles/units/heroes/hero_invoker_kid/invoker_kid_'
header=(REF/'dota'/(prefix+'quas_orb')).read_text().splitlines()[0]
def write(path,doc,h=header):
 p=CONTENT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(h+'\n'+re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',serialize(doc))+'\n')
source_vpks={'dota':Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk'),'deadlock':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')};indices={k:entries(p) for k,p in source_vpks.items()};textures={};imports={}
def texture(n):
 aliases={'materials/particles/light_flare/light_glow_01.vtex':'materials/particle/particle_flares/aircraft_blue.vtex','materials/particles/light_flare/light_flare_1.vtex':'materials/particle/particle_flares/aircraft_blue2.vtex'}
 aliases['materials/particle/particle_flares/particle_flare_004_mod.vtex']='materials/particle/particle_flares/particle_flare_004b_mod.vtex'
 resolved=n if any(n+'_c' in idx for idx in indices.values()) else aliases.get(n,n)
 if resolved in textures:return textures[resolved]['target']
 assert any(resolved+'_c' in idx for idx in indices.values()),('Missing texture',n,resolved)
 tag=next(k for k,idx in indices.items() if resolved+'_c' in idx);target='materials/invoker_rem/hand22/'+resolved.removeprefix('materials/');p=GAME/(target+'_c');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(read_entry(source_vpks[tag],indices[tag][resolved+'_c']));textures[resolved]={'source':resolved,'target':target,'game':tag};return target
def dimensions(doc,factor):
 doc['m_flConstantRadius']=doc.get('m_flConstantRadius',5.)*factor
 for n in walk(doc):
  for k in ('m_fRadiusMin','m_fRadiusMax','m_flRadiusMin','m_flRadiusMax','m_flInitialRadius','m_flRadiusGrowRate','m_flDepthBias'):
   if isinstance(n.get(k),(int,float)):n[k]*=factor
  if n.get('_class')=='C_INIT_InitFloat' and n.get('m_nOutputField',3)==3:
   for k in ('m_flLiteralValue','m_flRandomMin','m_flRandomMax'):
    if k in n['m_InputValue']:n['m_InputValue'][k]*=factor
  if n.get('_class') in ('C_OP_ClampScalar','C_OP_Noise','C_INIT_CreationNoise') and n.get('m_nField',n.get('m_nFieldOutput',3))==3:
   for k in ('m_flOutputMin','m_flOutputMax'):
    if k in n:n[k]*=factor
  if n.get('_class')=='C_OP_OscillateScalar' and n.get('m_nField',3)==3:
   for k in ('m_RateMin','m_RateMax'):
    if k in n:n[k]*=factor
  for k in ('m_Gravity','m_vecOutputMin','m_vecOutputMax'):
   if isinstance(n.get(k),list):n[k]=[x*factor for x in n[k]]
def import_effect(name,factor,dragon=False):
 target='particles/invoker_rem/hand22/'+name+'.vpcf'
 if target in imports:return target
 doc=parse_kv3((REF/'dota'/(prefix+name)).read_text());dimensions(doc,factor);imports[target]=name
 doc['m_bShouldHitboxesFallbackToRenderBounds']=True
 for n in walk(doc):
  for k,v in list(n.items()):
   if isinstance(v,str) and v.startswith('materials/') and v.endswith('.vtex'):n[k]='RES:'+texture(v)
  for k in ('m_nControlPointNumber','m_nCP'):
   if k in n:n[k]=0 if dragon else 3
  if n.get('m_nType') in ('PVEC_TYPE_CP_VALUE','PF_TYPE_CP_COMPONENT','PVEC_TYPE_CP_RELATIVE_POSITION'):n['m_nControlPoint']=0 if dragon else 3
  if not dragon and n.get('_class','').startswith('C_INIT_Create'):n['m_nControlPointNumber']=3
  # The helper has the original rig, but no Dota "hands" hitbox set.
  if dragon and n.get('_class')=='C_OP_LockToBone' and n.get('m_HitboxSetName')=='hands':
   n.clear();n.update(_class='C_OP_PositionLock',m_nControlPointNumber=0)
 for child in doc.get('m_Children',[]):
  original=child['m_ChildRef'];assert original.startswith(prefix),original;child['m_ChildRef']='RES:'+import_effect(original.removeprefix(prefix).removesuffix('.vpcf'),factor,dragon)
 doc['m_controlPointConfigurations']=[{'m_name':'preview'}];write(target,doc);return target
orbs=json.loads((ROOT/'config/v22_animated_orbs.json').read_text());radius_m=.048;radius=radius_m/.0254;gap=math.sqrt(3)*radius_m-.08;assert gap>.003
spec=importlib.util.spec_from_file_location('dm22',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
source=dm.load(str(CONTENT/plan['hero_dmx']));model=next(e for e in source.elements if e.type=='DmeModel');world={};shapes={}
def visit(e,parent):
 if 'transform' in e:
  t=e['transform'];a=np.eye(4);a[:3,:3]=Rotation.from_quat(list(t['orientation'])).as_matrix();a[:3,3]=list(t['position']);parent=parent@a;world[e.name]=parent
 if 'shape' in e:shapes[e['shape'].name]=(e['shape'],parent)
 for c in e.get('children',[]):visit(c,parent)
visit(model,np.eye(4));centers=[];handpoints=[];jointnames=[j.name for j in model['jointList']]
for name,(mesh,mat) in shapes.items():
 v=mesh['currentState'];pos=np.array([list(x) for x in v['position$0']]);pts=pos@mat[:3,:3].T+mat[:3,3]
 if name.startswith('Held_Orb_'):centers.append((pts.min(0)+pts.max(0))/2)
 elif name=='Invoker_Body':
  # Unified vertex arrays in this exporter; include fingers in the exclusion.
  for i,p in enumerate(pts):
   owners=[jointnames[j] for j,w in zip(v['blendindices$0'][i*4:i*4+4],v['blendweights$0'][i*4:i*4+4]) if w>.15]
   if any(n=='hand_R' or (n.endswith('_R') and any(t in n for t in ('finger','thumb','index','middle','ring','pinky'))) for n in owners):handpoints.append(p)
center=np.mean(centers,axis=0);handpoints=np.array(handpoints);outer=radius+.04/.0254;minimum=.6
direction=center-world['hand_R'][:3,3];direction/=np.linalg.norm(direction);shift=0.
while np.min(np.linalg.norm(handpoints-center,axis=1))-outer<minimum:center+=direction*.05;shift+=.05;assert shift<10
local=(np.linalg.inv(world['hand_R'])@np.r_[center,1])[:3]
model['children']=dm.make_array([c for c in model['children'] if not c.name.startswith('Held_Orb_')],dm.Element)
hero_dmx='models/invoker_rem/hand22/body_no_static_orbs.dmx';source.write(str(CONTENT/hero_dmx),'binary',9)
hero_path=CONTENT/plan['hero_model'];saved=ROOT/'assets/v22_reference/pre_fx_hero.vmdl'
if not saved.exists():shutil.copy2(hero_path,saved)
hero_text=saved.read_text();doc=parse_kv3(hero_text);nodes=doc['rootNode']['children'];render=next(n for n in nodes if n['_class']=='RenderMeshList');render['children'][0]['filename']=hero_dmx
attach=next(n for n in nodes if n['_class']=='AttachmentList')['children'];attach.append({'_class':'Attachment','name':'iv_orb_cluster22','parent_bone':'hand_R','relative_origin':local.tolist(),'relative_angles':[0.,0.,0.],'ignore_rotation':False,'weight':1.})
write(plan['hero_model'],doc,hero_text.splitlines()[0])
children=[];models=[]
for i,orb in enumerate(orbs):
 name=orb['name'];modelpath=f'models/invoker_rem/hand22/orb_{name}.vmdl';models.append(modelpath)
 write(modelpath,{'rootNode':{'_class':'RootNode','children':[{'_class':'BoneMarkupList','children':[],'bone_cull_type':'None'},{'_class':'RenderMeshList','children':[{'_class':'RenderMeshFile','name':name,'filename':f'models/invoker_rem/hand22/orb_{name}.dmx'}]},{'_class':'AnimationList','children':[{'_class':'AnimFile','name':orb['idle'],'source_filename':f'models/invoker_rem/hand22/anims/{orb["idle"]}.dmx','looping':True,'activity_name':'ACT_DOTA_IDLE','activity_weight':1,'fade_in_time':.2,'fade_out_time':.2}]}]}},hero_text.splitlines()[0])
 modelchild=f'particles/invoker_rem/hand22/{name}_model.vpcf'
 write(modelchild,{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':1,'m_flConstantRadius':1.,'m_Emitters':[{'_class':'C_OP_InstantaneousEmitter','m_nParticlesToEmit':{'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':1.}}],'m_Initializers':[{'_class':'C_INIT_CreateWithinSphere','m_nControlPointNumber':3,'m_fRadiusMin':0.,'m_fRadiusMax':0.}],'m_Operators':[{'_class':'C_OP_PositionLock','m_nControlPointNumber':3,'m_bLockRot':False},{'_class':'C_OP_EndCapTimedDecay'}],'m_Renderers':[{'_class':'C_OP_RenderModels','m_ModelList':[{'m_model':'RES:'+modelpath}],'m_bIgnoreRadius':True,'m_bAnimated':True,'m_ActivityName':'ACT_DOTA_IDLE','m_bOverrideTranslucentMaterials':False}],'m_controlPointConfigurations':[{'m_name':'preview'}]})
 effects={'quas':['glow','ice','mist','flakes_c','light'],'wex':['glow','electric','sparks','light'],'exort':['glow','fire','embers','light']}[name]
 effects=[n for n in effects if (REF/'dota'/(prefix+name+'_orb_'+n)).exists()]
 fx=[import_effect(name+'_orb_'+n,orb['scale']) for n in effects]
 theta=i*2*math.pi/3;offset=[radius*math.cos(theta),radius*math.sin(theta),0.];orbit=f'particles/invoker_rem/hand22/{name}_orbit.vpcf';children.append(orbit)
 write(orbit,{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':1,'m_flConstantRadius':1.,'m_flConstantLifespan':100000.,'m_Emitters':[{'_class':'C_OP_InstantaneousEmitter','m_nParticlesToEmit':{'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':1.}}],'m_Initializers':[{'_class':'C_INIT_CreateWithinBox','m_vecMin':offset,'m_vecMax':offset,'m_bLocalSpace':False,'m_nControlPointNumber':0}],'m_Operators':[{'_class':'C_OP_PositionLock','m_nControlPointNumber':0,'m_bLockRot':False},{'_class':'C_OP_MovementRotateParticleAroundAxis','m_nCP':0,'m_vecRotAxis':[0.,0.,1.],'m_flRotRate':60.,'m_bLocalSpace':False},{'_class':'C_OP_SetChildControlPoints','m_nFirstControlPoint':3,'m_bSetOrientation':True},{'_class':'C_OP_EndCapTimedDecay'}],'m_Children':[{'m_ChildRef':'RES:'+p} for p in [modelchild]+fx],'m_controlPointConfigurations':[{'m_name':'preview'}]})
ambient='particles/abilities/familiar/familiar_ambient_candle.vpcf';ui='particles/abilities/familiar/familiar_ambient_ui.vpcf';handambient='particles/invoker_rem/hand22/hand_orbit.vpcf'
for p in (handambient,):
 write(p,{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':0,'m_Children':[{'m_ChildRef':'RES:'+c} for c in children],'m_controlPointConfigurations':[{'m_name':'preview','m_drivers':[{'m_iControlPoint':0,'m_iAttachType':'PATTACH_POINT_FOLLOW','m_entityName':'self','m_attachmentName':'iv_orb_cluster22'}]}]})
for p in (ambient,ui):write(p,{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':0})
gd=next(n for n in nodes if n['_class']=='GameDataList')['children'];gd[:]=[n for n in gd if n.get('name')!='persona_hand_orbit22'];gd.append({'_class':'GenericGameData','name':'persona_hand_orbit22','game_class':'particle','game_keys':{'name':'RES:'+handambient,'attachment_point':'iv_orb_cluster22','attachment_type':'point_follow','attachment_offset':[0.,0.,0.]}});write(plan['hero_model'],doc,hero_text.splitlines()[0])
# Empty only the separate idle candle visuals, so no blue flame can remain.
suppressed=['familiar_ambient_candle_'+n for n in ('embers','flame','flame_rope','light','smoke_trail')]+['familiar_ambient_ui_candle_'+n for n in ('flame_rope','light','smoke_trail')]
for name in suppressed:write('particles/abilities/familiar/'+name+'.vpcf',{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':0})
dragonfactor=json.loads((ROOT/'config/v18_dragon_helper.json').read_text())['uniform_scale'];dragonfx=[import_effect('forge_spirit_ambient_'+n,dragonfactor,True) for n in ('fire','light')]
stockdragon='particles/abilities/familiar/familiar_sprite_ambient.vpcf';write(stockdragon,{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':0})
dragonambient='particles/invoker_rem/hand22/dragon_ambient.vpcf';write(dragonambient,{'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':0,'m_Children':[{'m_ChildRef':'RES:'+c} for c in dragonfx],'m_controlPointConfigurations':[{'m_name':'preview','m_drivers':[{'m_iControlPoint':0,'m_iAttachType':'PATTACH_POINT_FOLLOW','m_entityName':'self','m_attachmentName':'ability_apply'}]}]})
helper=CONTENT/plan['helper_model'];ht=helper.read_text();hd=parse_kv3(ht);gd=next(n for n in hd['rootNode']['children'] if n['_class']=='GameDataList')['children'];gd[:]=[n for n in gd if n.get('game_class')!='particle_cfg' and n.get('name')!='persona_dragon_ambient22'];gd.append({'_class':'GenericGameData','name':'persona_dragon_ambient22','game_class':'particle','game_keys':{'name':'RES:'+dragonambient,'attachment_point':'ability_apply','attachment_type':'point_follow','attachment_offset':[0.,0.,0.]}});write(plan['helper_model'],hd,ht.splitlines()[0])
seeds=[plan['hero_model'],plan['helper_model'],ambient,ui,handambient,dragonambient,stockdragon]+models+children+list(imports)+[f'particles/invoker_rem/hand22/{r["name"]}_model.vpcf' for r in orbs]+['particles/abilities/familiar/'+n+'.vpcf' for n in suppressed]
report={'seeds':seeds,'model_paths':models,'texture_imports':textures,'original_effect_imports':imports,'orbit_radius_m':radius_m,'period_seconds':6.,'phase_degrees':[0,120,240],'minimum_orb_surface_gap_m':gap,'hand_cluster_bind_position_source':center.tolist(),'hand_attachment_offset_source':local.tolist(),'hand_exclusion_vertex_count':len(handpoints),'minimum_swept_sphere_hand_gap_m':float(np.min(np.linalg.norm(handpoints-center,axis=1))-outer)*.0254,'extra_clearance_shift_m':shift*.0254,'removed_static_orb_meshes':3,'suppressed_idle_candle_particles':suppressed,'dragon_effect_scale':dragonfactor,'live_game_tested':False}
(ROOT/'config/v22_orbit_fx.json').write_text(json.dumps(report,indent=2));print('PREPARED ORBIT/IDLES/EFFECTS',len(imports),'Dota effects;',len(textures),'textures; clearance',report['minimum_swept_sphere_hand_gap_m'])
