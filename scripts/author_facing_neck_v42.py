"""Hero-facing orb frames and bounded neck posture in an isolated cumulative addon."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3,serialize,walk,save
sdk=ROOT.parent/'tools/Reduced_CSDK_13';old=json.loads((ROOT/'config/runtime_v41_plan.json').read_text());p=copy.deepcopy(old);p.update(version='0.1.0-runtime-test.42-orb-facing-neck-stability',base='staging/v41_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_facing42'),game=str(sdk/'game/citadel_addons/invoker_rem_facing42'));content=Path(p['content']);game=Path(p['game']);content.mkdir(parents=True,exist_ok=True);shutil.copytree(ROOT/p['base'],game,dirs_exist_ok=True);source=Path(old['content']);text=(source/p['hero_model']).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children']
for n in walk(doc):
 for v in n.values():
  if isinstance(v,str) and len(v)<240 and (source/v).is_file():
   out=content/v;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/v,out)
cs=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];neck=next(n for n in cs if n.get('name')=='persona_neck_translation_damping');head=next(n for n in cs if n.get('name')=='persona_head_extension_damping');neck['children'][0]['weight']=1.;head['children'][0]['weight']=1.
bind=json.loads((ROOT/'reports/v41_model.json').read_text())['m_modelSkeleton'];ib=bind['m_boneName'].index('head');qneck=np.array(bind['m_boneRotParent'][bind['m_boneName'].index('neck_0')]);targetrot=R.from_rotvec(R.from_quat(qneck).as_rotvec()*.5).as_quat();headpos=np.array(bind['m_bonePosParent'][ib])*.45+np.array(head['children'][1]['relative_origin'])*.55;head['children'][1]['relative_origin']=headpos.tolist()
orient={'_class':'AnimConstraintOrient','name':'persona_neck_posture_bound42','children':[{'_class':'AnimConstraintSlave','parent_bone':'neck_0','weight':.86,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'spine_3','weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[-0.,float(R.from_quat(targetrot).as_euler('ZYX',degrees=True)[0]),0.]}]}
# ModelDoc angles are pitch,yaw,roll; this is the bind frame's pure local Z turn.
cs.insert(cs.index(head),orient)
hitset=next(n for n in next(n for n in nodes if n['_class']=='HitboxSetList')['children'] if n.get('name')=='iv_orb36_fx')
for i,offset in ((5,[0.,0.,0.]),(6,[0.,0.,1.])):hitset['children'].append({'_class':'HitboxCapsule','name':f'orb42_root_{i}','parent_bone':'root_motion','radius':.001,'point0':offset,'point1':offset,'surface_property':'default','translation_only':False,'group_id':0})
def write(path,data,header):
 out=content/path;out.parent.mkdir(parents=True,exist_ok=True);raw=header+'\n'+serialize(data)+'\n';raw=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',raw);raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);out.write_text(raw)
write(p['hero_model'],doc,text.splitlines()[0]);fxsource=Path(json.loads((ROOT/'config/runtime_v37_plan.json').read_text())['content']);fxbase='particles/invoker_rem/reading36/';root='particles/invoker_rem/hand22/hand_orbit.vpcf';paths=[fxbase+'guide_'+str(i)+'.vpcf' for i in range(1,5)]+[fxbase+'layout.vpcf']+[fxbase+o+s+'.vpcf' for o in ('quas','wex','exort') for s in ('_orbit','_model')];docs={path:parse_kv3((fxsource/path).read_text()) for path in paths};headers={path:(fxsource/path).read_text().splitlines()[0] for path in paths}
for i,cp in ((5,18),(6,19)):
 name=fxbase+f'guide_{i}.vpcf';d=copy.deepcopy(docs[fxbase+'guide_4.vpcf']);d['m_nGroupID']=125+i;d['m_Initializers'][0]['m_nDesiredHitbox']['m_flLiteralValue']=float(i);docs[name]=d;headers[name]=headers[fxbase+'guide_4.vpcf']
# Preserve all existing CP forwarding; extend the one-child guide chain.
for i in (4,5,6):
 name=fxbase+f'guide_{i}.vpcf';child=fxbase+(f'guide_{i+1}.vpcf' if i<6 else 'layout.vpcf');d=docs[name];d['m_Children']=[{'m_ChildRef':'RES:'+child}];group=docs[child]['m_nGroupID'];inherited=[10,11,12,13]+([16] if i>=5 else [])+([18] if i==6 else []);outcp={4:16,5:18,6:19}[i];d['m_PreEmissionOperators']=[{'_class':'C_OP_SetParentControlPointsToChildCP','m_nChildGroupID':group,'m_nChildControlPoint':cp,'m_nNumControlPoints':1,'m_nFirstSourcePoint':cp,'m_bSetOrientation':False} for cp in inherited];d['m_Operators']=[d['m_Operators'][0],{'_class':'C_OP_SetChildControlPoints','m_nChildGroupID':group,'m_nFirstControlPoint':outcp,'m_nNumControlPoints':1,'m_nFirstSourcePoint':{'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':0},'m_bSetOrientation':False}]
def forward(cp,child):return {'_class':'C_OP_SetParentControlPointsToChildCP','m_nChildGroupID':docs[child]['m_nGroupID'],'m_nChildControlPoint':cp,'m_nNumControlPoints':1,'m_nFirstSourcePoint':cp,'m_bSetOrientation':False}
layout=docs[fxbase+'layout.vpcf']
for o in ('quas','wex','exort'):
 orbit=fxbase+o+'_orbit.vpcf';model=fxbase+o+'_model.vpcf'
 for cp in (18,19):layout['m_PreEmissionOperators'].append(forward(cp,orbit));docs[orbit]['m_PreEmissionOperators'].append(forward(cp,model))
 d=docs[model];d['m_Renderers'][0]['m_bIgnoreNormal']=True
 d['m_Operators'].extend([{'_class':'C_OP_SetVectorAttributeToVectorExpression','m_nExpression':'VECTOR_EXPRESSION_ADD','m_vInput1':{'m_nType':'PVEC_TYPE_CP_DELTA','m_nControlPoint':19,'m_nDeltaControlPoint':18},'m_vInput2':{'m_nType':'PVEC_TYPE_LITERAL','m_vLiteralValue':[0.,0.,0.]},'m_nOutputField':17,'m_bNormalizedOutput':True},{'_class':'C_OP_RemapVectorToRotations','m_vecInput':{'m_nType':'PVEC_TYPE_PARTICLE_VECTOR','m_nVectorAttribute':17},'m_vecRotation':{'m_nType':'PVEC_TYPE_FLOAT_COMPONENTS','m_FloatComponentX':{'m_nType':'PF_TYPE_CONTROL_POINT_COMPONENT','m_nControlPoint':15,'m_nVectorComponent':0,'m_nMapType':'PF_MAP_TYPE_REMAP','m_flInput0':0.,'m_flInput1':1.,'m_flOutput0':-90.,'m_flOutput1':0.},'m_FloatComponentY':{'m_nType':'PF_TYPE_CONTROL_POINT_COMPONENT','m_nControlPoint':15,'m_nVectorComponent':0,'m_nMapType':'PF_MAP_TYPE_REMAP','m_flInput0':0.,'m_flInput1':1.,'m_flOutput0':-90.,'m_flOutput1':0.},'m_FloatComponentZ':{'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':0.}}}])
for path,d in docs.items():write(path,d,headers[path])
p['seeds']=[p['hero_model']]+list(docs);p['compile_sources']=p['seeds'];(ROOT/'config/runtime_v42_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v42_facing_neck.json').write_text(json.dumps({'neck_orientation_weight':.86,'neck_maximum_deviation_from_neutral_degrees':25.2,'neck_neutral_quaternion':targetrot.tolist(),'head_fixed_offset_source':headpos.tolist(),'neck_constraints':[neck,orient,head],'root_direction_CP_pair':[18,19],'model_facing_ignore_default_up_normal':True,'hand_to_reading_orientation_blend_CP':15,'orbit_position_and_scale_unchanged':True},indent=2));print('AUTHORED',len(p['seeds']),'resources')
