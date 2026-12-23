"""Exercise actual compiled CP exporters without implicit child inheritance.

Native particle execution is still an in-game test; this validates the authored
publication graph and its math with real compiled model pose inputs.
"""
import copy,json,math
import numpy as np
from runtime_common import ROOT
fx=json.loads((ROOT/'reports/v37_compiled_fx.json').read_text());poses=json.loads((ROOT/'reports/v37_compiled_anchor_inputs.json').read_text());root='particles/invoker_rem/hand22/hand_orbit.vpcf';base='particles/invoker_rem/reading36/';identity=np.eye(3);states={};rows=[]
def state(path):
 if path not in states:states[path]={'cp':np.zeros((64,3)),'rot':[identity.copy() for _ in range(64)]}
 return states[path]
def scalar(d,s):
 if not isinstance(d,dict):return d
 t=d.get('m_nType','PF_TYPE_LITERAL')
 if t=='PF_TYPE_LITERAL':return d.get('m_flLiteralValue',0.)
 assert t=='PF_TYPE_CONTROL_POINT_COMPONENT',d
 x=s['cp'][d.get('m_nControlPoint',0),d.get('m_nVectorComponent',0)]
 if d.get('m_nMapType')=='PF_MAP_TYPE_REMAP':x=np.interp(x,[d.get('m_flInput0',0),d.get('m_flInput1',1)],[d.get('m_flOutput0',0),d.get('m_flOutput1',1)])
 return float(x)
def vector(d,s):
 if d['m_nType']=='PVEC_TYPE_CP_VALUE':return s['cp'][d['m_nControlPoint']].copy()
 if d['m_nType']=='PVEC_TYPE_LITERAL':return np.array(d['m_vLiteralValue'])
 assert d['m_nType']=='PVEC_TYPE_FLOAT_COMPONENTS';return np.array([scalar(d['m_FloatComponent'+k],s) for k in 'XYZ'])
def simulate(path,guide):
 d=fx[path];s=state(path)
 def children(group):return [c['m_ChildRef'] for c in d.get('m_Children',[]) if fx[c['m_ChildRef']]['m_nGroupID']==group]
 for o in d.get('m_PreEmissionOperators',[]):
  cls=o['_class']
  if cls=='C_OP_SetParentControlPointsToChildCP':
   targets=children(o['m_nChildGroupID']);assert len(targets)==1
   target=state(targets[0]);source=o.get('m_nFirstSourcePoint',0);dest=o.get('m_nChildControlPoint',0);target['cp'][dest]=s['cp'][source]
   if o.get('m_bSetOrientation'):target['rot'][dest]=s['rot'][source].copy()
  elif cls=='C_OP_DistanceBetweenCPsToCP':s['cp'][o['m_nOutputCP'],o.get('m_nOutputCPField',0)]=np.linalg.norm(s['cp'][o['m_nStartCP']]-s['cp'][o['m_nEndCP']])
  elif cls=='C_OP_SetControlPointFieldToScalarExpression':
   a=scalar(o['m_flInput1'],s);b=scalar(o['m_flInput2'],s);value=a*b if o['m_nExpression']=='SCALAR_EXPRESSION_MUL' else (a/b if abs(b)>1e-10 else 0.);s['cp'][o['m_nOutputCP'],o.get('m_nOutVectorField',0)]=value
  elif cls=='C_OP_RemapCPtoCP':
   value=float(np.clip(s['cp'][o['m_nInputControlPoint'],o.get('m_nInputField',0)],0,1));dest=o['m_nOutputControlPoint'];field=o.get('m_nOutputField',0);s['cp'][dest,field]+=(value-s['cp'][dest,field])*o.get('m_flInterpRate',1.)
  elif cls=='C_OP_SetControlPointToVectorExpression':
   a=vector(o['m_vInput1'],s);b=vector(o['m_vInput2'],s);s['cp'][o['m_nOutputCP']]=a+(b-a)*scalar(o['m_flLerp'],s) if o.get('m_nExpression','VECTOR_EXPRESSION_ADD')=='VECTOR_EXPRESSION_LERP' else a+b
  elif cls=='C_OP_SetControlPointRotation':
   angle=math.radians(scalar(o['m_flRotRate'],s))/30;c=math.cos(angle);v=math.sin(angle);s['rot'][o['m_nCP']]=s['rot'][o['m_nCP']]@np.array([[c,-v,0],[v,c,0],[0,0,1]])
  elif cls=='C_OP_SetSingleControlPointPosition':
   transform=o['m_transformInput']['m_nControlPoint'];s['cp'][o['m_nCP1']]=s['cp'][transform]+s['rot'][transform]@vector(o['m_vecCP1Pos'],s)
  # Other inherited FX preoperators affect visuals, not this anchor path.
 if '/guide_' in path:
  index=int(path.rsplit('guide_',1)[1].split('.')[0]);particle=guide[index]
  for o in d['m_Operators']:
   if o['_class']=='C_OP_SetChildControlPoints':
    targets=children(o['m_nChildGroupID']);assert len(targets)==1;state(targets[0])['cp'][o['m_nFirstControlPoint']]=particle
 for child in d.get('m_Children',[]):simulate(child['m_ChildRef'],guide)
def run(pose,translation,scale,failed_guides=False):
 global states
 states={};g=np.array(pose['guide_world_m'])/.0254*scale+translation;state(root)['cp'][0]=g[0]
 if failed_guides:g[1:]=0.
 for step in range(150):simulate(root,g)
 u=state(base+'layout.vpcf')['cp'][15,0];actual=[]
 center=g[0]*(1-u)+g[1]*u+np.array([0,0,4*.22/.0254*u*(1-u)])
 for orb in ('quas','wex','exort'):
  orbit=state(base+orb+'_orbit.vpcf');model=state(base+orb+'_model.vpcf');assert np.max(np.abs(model['cp'][3]-orbit['cp'][3]))<1e-8;assert abs(model['cp'][15,0]-u)<1e-8;actual.append(model['cp'][3].copy());r=scalar(fx[base+orb+'_orbit.vpcf']['m_PreEmissionOperators'][0]['m_vecCP1Pos']['m_FloatComponentX'],orbit)
 actual=np.array(actual);error=float(np.linalg.norm(actual.mean(0)-center)*.0254);assert error<1e-8,error
 if pose['state']<.001 or failed_guides:assert np.linalg.norm(center-g[0])*.0254<.001
 elif pose['state']>.999:assert np.linalg.norm(center-g[1])*.0254<.001
 # Every connected model/FX child receives both CP3 and CP15 explicitly.
 for path,d in fx.items():
  if path==root or '/guide_' in path or path==base+'layout.vpcf':continue
  for c in d.get('m_Children',[]):
   child=state(c['m_ChildRef']);assert np.max(np.abs(child['cp'][3]-state(path)['cp'][3]))<1e-8;assert np.max(np.abs(child['cp'][15]-state(path)['cp'][15]))<1e-8
 rows.append({'clip':pose['clip'],'frame':pose['frame'],'entity_translation_source':list(translation),'entity_scale':scale,'failed_model_guides':failed_guides,'smoothed_state':u,'maximum_center_error_m':error,'center_world_m':(center*.0254).tolist(),'hand_world_m':(g[0]*.0254).tolist()})
for pose in poses:
 for translation,scale in [(np.zeros(3),1.),(np.array([1200.,-800.,160.]),1.),(np.array([-400.,900.,40.]),.75)]:run(pose,translation,scale)
run(poses[0],np.array([1200.,-800.,160.]),1.,True)
report={'passed':True,'samples':rows,'strict_child_control_points_start_unbound':True,'explicit_exports_cover_all_active_model_and_FX_children':True,'restored_hand_anchor_does_not_require_model_guides':True,'non_origin_and_scaled_owner_cases_pass':True,'native_particle_system_or_live_game_executed':False};(ROOT/'reports/v37_anchor_flow_review.json').write_text(json.dumps(report,indent=2));print('EXPLICIT ANCHOR FLOW PASSED',len(rows),'cases; maximum center error',max(r['maximum_center_error_m'] for r in rows))
