"""Reading-state FX guides, smoothed hand/head travel and equal overhead orbs."""
import copy,json,re,math,struct
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm
def token(name):
 b=name.lower().encode();h=0x31415926^len(b);m=0x5bd1e995;i=0
 while i+4<=len(b):
  k=struct.unpack_from('<I',b,i)[0];k=k*m&0xffffffff;k^=k>>24;k=k*m&0xffffffff;h=(h*m&0xffffffff)^k;i+=4
 if i<len(b):h=((h^int.from_bytes(b[i:],'little'))*m)&0xffffffff
 h^=h>>13;h=h*m&0xffffffff;return h^(h>>15)
p=json.loads((ROOT/'config/runtime_v36_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v35_plan.json').read_text());content=Path(p['content']);source=Path(old['content']);ref=json.loads((ROOT/'config/v36_reading_reference.json').read_text());base='particles/invoker_rem/reading36/';changed=[]
def write(path,d,header):
 out=content/path;out.parent.mkdir(parents=True,exist_ok=True);text=header+'\n'+serialize(d)+'\n';text=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',text);text=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',text);out.write_text(text);changed.append(path)
text=(content/p['hero_model']).read_text();hero=parse_kv3(text);nodes=hero['rootNode']['children'];cs=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];rule=next(c for c in cs if c.get('name')=='persona_head_extension_damping');rule['children'][1]['relative_origin']=ref['head_constraint_target_source'];dyn=json.loads((ROOT/'config/v21_garment_dynamics.json').read_text());next(c for c in dyn['neck_constraints'] if c['name']=='persona_head_extension_damping')['children'][1]['relative_origin']=ref['head_constraint_target_source'];(ROOT/'config/v36_garment_dynamics.json').write_text(json.dumps(dyn,indent=2))
name='iv_orb36_state';body=dm.load(str(source/old['hero_dmx']));body.allow_random_ids=True;model=next(e for e in body.elements if e.type=='DmeModel');head=next(j for j in model['jointList'] if j.name=='head');t=body.add_element(name,'DmeTransform');t['position']=dm.Vector3([0.,0.,0.]);t['orientation']=dm.Quaternion([0.,0.,0.,1.]);j=body.add_element(name,'DmeJoint');j['transform']=t;j['children']=dm.make_array([],dm.Element);head['children'].append(j);model['jointList'].append(j)
for state in model['baseStates']:
 bt=body.add_element(name,'DmeTransform');bt['position']=t['position'];bt['orientation']=t['orientation'];state['transforms'].append(bt)
outpath='models/invoker_rem/reading36/body_orb_state.dmx';out=content/outpath;out.parent.mkdir(parents=True,exist_ok=True);body.write(str(out),'binary',9);p['hero_dmx']=outpath;next(n for n in nodes if n['_class']=='RenderMeshList')['children'][0]['filename']=outpath
book=next(c for c in cs if c.get('m_name')=='persona_book_skeletal_open27');state=copy.deepcopy(book);state['m_name']='persona_reading_orbs36';state['m_slaves']=[{'m_nBoneHash':token(name),'m_flWeight':1.,'m_qBaseOrientation':[0.,0.,0.,1.],'m_vBasePosition':[0.,0.,0.]}]
for sample in state['m_inputList']:
 u=max(0.,min(1.,(sample['m_inputValue'][2]-40)/8));u=u*u*(3-2*u);sample['m_outputTransformList']=[[u,0.,0.,1.,0.,0.,0.,1.]]
cs.extend([{'_class':'AnimConstraintParent','name':'iv_orb36_state_closed','children':[{'_class':'AnimConstraintSlave','parent_bone':name,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'head','weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]}]},state])
attachments=next(n for n in nodes if n['_class']=='AttachmentList')['children'];hand=next(a for a in attachments if a['name']=='iv_orb_cluster22');attachments.append({'_class':'Attachment','name':'iv_orb36_root','parent_bone':'root_motion','relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.],'weight':1.,'ignore_rotation':False})
# A separate FX-only hitbox set leaves the original combat hitbox set unchanged.
hitboxes=[]
for i,(bone,pos) in enumerate([('hand_R',hand['relative_origin']),('spine_3',ref['overhead_center_spine3_local_source']),(name,[0.,0.,0.]),('head',[0.,0.,0.]),('head',[1.,0.,0.])]):hitboxes.append({'_class':'HitboxCapsule','name':f'orb36_fx_{i}','parent_bone':bone,'radius':.001,'point0':pos,'point1':pos,'surface_property':'default','translation_only':False,'group_id':0})
next(n for n in nodes if n['_class']=='HitboxSetList')['children'].append({'_class':'HitboxSet','name':'iv_orb36_fx','children':hitboxes})
hook=next(g for g in next(n for n in nodes if n['_class']=='GameDataList')['children'] if g.get('name')=='persona_hand_orbit22');hook['game_keys']['attachment_point']='iv_orb36_root'
write(p['hero_model'],hero,text.splitlines()[0]);header=(source/'particles/invoker_rem/hand22/hand_orbit.vpcf').read_text().splitlines()[0]
def literal(v):return {'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':v}
def cp(v=15,lo=0.,hi=1.,component=0,start=0.):return {'m_nType':'PF_TYPE_CONTROL_POINT_COMPONENT','m_nControlPoint':v,'m_nVectorComponent':component,'m_nMapType':'PF_MAP_TYPE_REMAP','m_flInput0':start,'m_flInput1':1.,'m_flOutput0':lo,'m_flOutput1':hi}
def vec(x,y,z):return {'m_nType':'PVEC_TYPE_FLOAT_COMPONENTS','m_FloatComponentX':x,'m_FloatComponentY':y,'m_FloatComponentZ':z}
def add_arch(d):
 ops=d['m_PreEmissionOperators'];lerp=next(n for n in ops if n['_class']=='C_OP_SetControlPointToVectorExpression');lerp['m_nOutputCP']=5;idx=ops.index(lerp);ops.insert(idx,{'_class':'C_OP_SetControlPointFieldToScalarExpression','m_nExpression':'SCALAR_EXPRESSION_MUL','m_flInput1':cp(),'m_flInput2':cp(lo=1.,hi=0.),'m_nOutputCP':18,'m_nOutVectorField':0});ops.insert(ops.index(lerp)+1,{'_class':'C_OP_SetControlPointToVectorExpression','m_nOutputCP':4,'m_nExpression':'VECTOR_EXPRESSION_ADD','m_vInput1':{'m_nType':'PVEC_TYPE_CP_VALUE','m_nControlPoint':5},'m_vInput2':vec(literal(0.),literal(0.),cp(v=18,lo=0.,hi=4*.22/.0254))})
def system():return {'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':0,'m_controlPointConfigurations':[{'m_name':'preview'}]}
guides=[]
for i in range(5):
 path=base+f'guide_{i}.vpcf';d=system();d.update(m_nMaxParticles=1,m_flConstantLifespan=100000.,m_Emitters=[{'_class':'C_OP_InstantaneousEmitter','m_nParticlesToEmit':literal(1)}],m_Initializers=[{'_class':'C_INIT_CreateOnModel','m_modelInput':{'m_nType':'PM_TYPE_CONTROL_POINT','m_nControlPoint':0},'m_HitboxSetName':'iv_orb36_fx','m_nDesiredHitbox':literal(i),'m_vecHitBoxScale':{'m_nType':'PVEC_TYPE_LITERAL','m_vLiteralValue':[0.,0.,0.]},'m_bUseBones':False}],m_Operators=[{'_class':'C_OP_LockToBone','m_HitboxSetName':'iv_orb36_fx','m_bRigid':True,'m_flLifeTimeFadeEnd':0.},{'_class':'C_OP_SetControlPointsToParticle','m_nFirstControlPoint':(10+i if i<4 else 16),'m_nNumControlPoints':1,'m_nFirstSourcePoint':0,'m_nSetParent':'PARTICLE_SET_PARENT_ROOT'}]);write(path,d,header);guides.append(path)
layout=system();layout['m_PreEmissionOperators']=[{'_class':'C_OP_DistanceBetweenCPsToCP','m_nStartCP':12,'m_nEndCP':13,'m_nOutputCP':14,'m_nOutputCPField':0,'m_flInputMin':0.,'m_flInputMax':1.,'m_flOutputMin':0.,'m_flOutputMax':1.},{'_class':'C_OP_RemapCPtoCP','m_nInputControlPoint':14,'m_nOutputControlPoint':15,'m_nInputField':0,'m_nOutputField':0,'m_flInputMin':0.,'m_flInputMax':1.,'m_flOutputMin':0.,'m_flOutputMax':1.,'m_flInterpRate':ref['state_smoothing_per_step']},{'_class':'C_OP_SetControlPointToVectorExpression','m_nOutputCP':4,'m_vInput1':{'m_nType':'PVEC_TYPE_CP_VALUE','m_nControlPoint':10},'m_vInput2':{'m_nType':'PVEC_TYPE_CP_VALUE','m_nControlPoint':11},'m_flLerp':cp(),'m_nExpression':'VECTOR_EXPRESSION_LERP'},{'_class':'C_OP_SetControlPointRotation','m_nCP':4,'m_vecRotAxis':{'m_nType':'PVEC_TYPE_LITERAL','m_vLiteralValue':[0.,0.,1.]},'m_flRotRate':literal(60),'m_nLocalCP':-1}]
oldpose=json.loads((ROOT/'reports/v34_pose_review.json').read_text());scales={r['orb']:ref['equal_reading_orb_radius_m']/r['maximum_radius_m'] for r in oldpose['compiled_orb_idles']};fxcopies={}
def effect(path,orb):
 target=base+Path(path).name
 if target in fxcopies:return target
 fxcopies[target]=path;d=parse_kv3((source/path).read_text());ratio=scales[orb]
 for child in d.get('m_Children',[]):child['m_ChildRef']='RES:'+effect(child['m_ChildRef'],orb)
 for renderer in d.get('m_Renderers',[]):
  cls=renderer['_class']
  if cls in ('C_OP_RenderSprites','C_OP_RenderTrails'):
   oldscale=renderer.get('m_flRadiusScale',literal(1));oldscale=oldscale.get('m_flLiteralValue',1) if isinstance(oldscale,dict) else oldscale;renderer['m_flRadiusScale']=cp(lo=oldscale,hi=oldscale*ratio,start=.3)
 if any(r['_class']=='C_OP_RenderDeferredLight' for r in d.get('m_Renderers',[])):d.setdefault('m_Operators',[]).append({'_class':'C_OP_SetFloat','m_nOutputField':3,'m_InputValue':cp(lo=1.,hi=ratio,start=.3),'m_nSetMethod':'PARTICLE_SET_SCALE_INITIAL_VALUE'})
 write(target,d,header);return target
orbits=[]
for i,orb in enumerate(('quas','wex','exort')):
 original=parse_kv3((source/f'particles/invoker_rem/hand22/{orb}_orbit.vpcf').read_text());children=[]
 for c in original['m_Children']:
  path=c['m_ChildRef']
  if path.endswith('_model.vpcf'):
   d=parse_kv3((source/path).read_text())
   for r in d['m_Renderers']:
    r['m_vecComponentScale']=vec(cp(lo=1.,hi=scales[orb],start=.3),cp(lo=1.,hi=scales[orb],start=.3),cp(lo=1.,hi=scales[orb],start=.3));r['m_bForceLoopingAnimation']=True
   new=base+orb+'_model.vpcf';write(new,d,header)
  else:new=effect(path,orb)
  children.append({'m_ChildRef':'RES:'+new})
 theta=i*2*math.pi/3;d=system();d['m_PreEmissionOperators']=[{'_class':'C_OP_SetSingleControlPointPosition','m_nCP1':3,'m_vecCP1Pos':vec(cp(lo=ref['closed_orbit_radius_m']/.0254*math.cos(theta),hi=ref['reading_orbit_radius_m']/.0254*math.cos(theta)),cp(lo=ref['closed_orbit_radius_m']/.0254*math.sin(theta),hi=ref['reading_orbit_radius_m']/.0254*math.sin(theta)),literal(0.)),'m_transformInput':{'m_nType':'PT_TYPE_CONTROL_POINT','m_nControlPoint':4,'m_bUseOrientation':True}}];d['m_Children']=children;path=base+orb+'_orbit.vpcf';write(path,d,header);orbits.append(path)
layout['m_Children']=[{'m_ChildRef':'RES:'+n} for n in orbits];layoutpath=base+'layout.vpcf';layout['m_PreEmissionOperators'][0].update(m_flInputMax=1024.,m_flOutputMax=1024.);reference_distance=copy.deepcopy(layout['m_PreEmissionOperators'][0]);reference_distance.update(m_nStartCP=16,m_nOutputCPField=1);layout['m_PreEmissionOperators'].insert(1,reference_distance);layout['m_PreEmissionOperators'].insert(2,{'_class':'C_OP_SetControlPointFieldToScalarExpression','m_nExpression':'SCALAR_EXPRESSION_DIVIDE','m_flInput1':{'m_nType':'PF_TYPE_CONTROL_POINT_COMPONENT','m_nControlPoint':14,'m_nVectorComponent':0},'m_flInput2':{'m_nType':'PF_TYPE_CONTROL_POINT_COMPONENT','m_nControlPoint':14,'m_nVectorComponent':1},'m_nOutputCP':17,'m_nOutVectorField':0});layout['m_PreEmissionOperators'][3]['m_nInputControlPoint']=17;add_arch(layout);write(layoutpath,layout,header);d=system();d['m_Children']=[{'m_ChildRef':'RES:'+n} for n in guides+[layoutpath]];write('particles/invoker_rem/hand22/hand_orbit.vpcf',d,header)
p['seeds']=list(dict.fromkeys(changed));(ROOT/'config/runtime_v36_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v36_orb_state.json').write_text(json.dumps({'reference':ref,'state_bone':name,'state_constraint':state,'fx_only_hitboxes':hitboxes,'native_default_combat_hitboxes_unchanged':True,'guide_control_points':[10,11,12,13,16],'raw_state_cp':14,'smoothed_state_cp':15,'spin_cp':4,'model_scale_factors_at_reading':scales,'particle_sources':changed,'original_orb_model_and_idle_resources_unchanged':True,'native_runtime_untested':True},indent=2));print('AUTHORED READING ORBS',len(changed),'resources; reading scales',scales)
