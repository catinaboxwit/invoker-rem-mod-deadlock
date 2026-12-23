"""Right open palm, 1.3x animated orbs and half-radius elemental rendering."""
import copy,json,math,re
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,R,euler
plan=json.loads((ROOT/'config/runtime_v34_plan.json').read_text());base=json.loads((ROOT/'config/runtime_v33_plan.json').read_text());content=Path(plan['content']);source=Path(base['content']);ref=json.loads((ROOT/'config/v34_open_hand.json').read_text());changes=[]
def write(path,doc,header):
 out=content/path;out.parent.mkdir(parents=True,exist_ok=True);text=header+'\n'+serialize(doc)+'\n';text=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',text);text=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',text);out.write_text(text);changes.append(path)
text=(source/plan['hero_model']).read_text();md=parse_kv3(text);nodes=md['rootNode']['children'];constraints=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];wrist=next(n for n in constraints if n.get('name')=='claw_palm_up24');wrist['children'][1]['relative_angles']=euler(ref['wrist_relative_forearm_xyzw'])
for c in constraints:
 if c.get('name','').startswith('persona_claw23_'):
  name=c['children'][0]['parent_bone'];frame=ref['finger_frames_relative_hand'][name];c['children'][1].update(relative_origin=frame['position_source'],relative_angles=euler(frame['rotation_xyzw']))
attachments=next(n for n in nodes if n['_class']=='AttachmentList')['children']
for name in ('iv_orb_cluster22','muzzle_fx'):
 a=next(n for n in attachments if n['name']==name);assert a['parent_bone']=='hand_R';a['relative_origin']=ref['orb_attachment_offset_source']
write(plan['hero_model'],md,text.splitlines()[0]);scales=[]
for orb in ('quas','wex','exort'):
 path=f'models/invoker_rem/hand22/orb_{orb}.vmdl';text=(source/path).read_text();model=parse_kv3(text)
 files={n[k] for n in walk(model) for k in ('filename','source_filename') if isinstance(n.get(k),str) and n[k].endswith('.dmx')}
 for file in files:
  doc=dm.load(str(source/file))
  for element in doc.elements:
   if element.type=='DmeTransform':element['position']=dm.Vector3([float(v)*1.3 for v in element['position']])
   if 'position$0' in element:element['position$0']=dm.make_array([dm.Vector3([float(x)*1.3 for x in v]) for v in element['position$0']],dm.Vector3)
   if element.type=='DmeChannel' and element.get('toAttribute')=='position':
    for layer in element['log']['layers']:layer['values']=dm.make_array([dm.Vector3([float(x)*1.3 for x in v]) for v in layer['values']],dm.Vector3)
  out=content/file;out.parent.mkdir(parents=True,exist_ok=True);doc.write(str(out),'binary',9)
 write(path,model,text.splitlines()[0]);scales.append({'orb':orb,'model':path,'files':sorted(files),'uniform_mesh_bind_and_position_animation_scale':1.3})
 path=f'particles/invoker_rem/hand22/{orb}_orbit.vpcf';text=(source/path).read_text();d=parse_kv3(text)
 for n in walk(d):
  if n.get('_class')=='C_INIT_CreateWithinBox':
   for k in ('m_vecMin','m_vecMax'):n[k]=[v*1.3 for v in n[k]]
 write(path,d,text.splitlines()[0])
effect_report=[]
for path in sorted((source/'particles/invoker_rem/hand22').glob('*_orb_*.vpcf')):
 text=path.read_text();d=parse_kv3(text);renderers=[]
 for n in walk(d):
  cls=n.get('_class','')
  if cls in ('C_OP_RenderSprites','C_OP_RenderTrails','C_OP_RenderDeferredLight'):
   old=copy.deepcopy(n.get('m_flRadiusScale',1.))
   if cls=='C_OP_RenderDeferredLight':n['m_flRadiusScale']=float(old)*.5
   else:
    value=copy.deepcopy(old) if isinstance(old,dict) else {'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':float(old)}
    assert value.get('m_nType','PF_TYPE_LITERAL')=='PF_TYPE_LITERAL',(path,cls,value)
    value['m_flLiteralValue']=value.get('m_flLiteralValue',1.)*.5;n['m_flRadiusScale']=value
   for k in ('m_flMinSize','m_flMaxSize','m_flMaxLength'):
    if k in n:n[k]*=.5
   renderers.append({'class':cls,'before_radius_scale':old,'after_radius_scale':n['m_flRadiusScale']})
  if cls.startswith('C_INIT_Create'):
   for k in ('m_fRadiusMin','m_fRadiusMax','m_flInitialRadius','m_fSpeedMin','m_fSpeedMax','m_flInitialSpeedMin','m_flInitialSpeedMax'):
    if isinstance(n.get(k),(int,float)):n[k]*=.5
  for k in ('m_Gravity','m_vecVelocityMin','m_vecVelocityMax'):
   if isinstance(n.get(k),list):n[k]=[v*.5 for v in n[k]]
  if cls in ('C_INIT_InitialVelocityNoise','C_OP_VectorNoise','C_OP_OscillateVector'):
   for k in ('m_vecOutputMin','m_vecOutputMax','m_RateMin','m_RateMax'):
    if isinstance(n.get(k),list):n[k]=[v*.5 for v in n[k]]
 rel=path.relative_to(source).as_posix();write(rel,d,text.splitlines()[0]);effect_report.append({'path':rel,'renderer_radius_multiplier':.5,'spawn_and_motion_spread_multiplier':.5,'renderers':renderers})
plan['seeds']=list(dict.fromkeys(changes));(ROOT/'config/runtime_v34_plan.json').write_text(json.dumps(plan,indent=2));(ROOT/'config/v34_hand_orbs.json').write_text(json.dumps({'right_hand':ref,'orbs':scales,'effects':effect_report,'orbit_radius_m':.048*1.3,'period_seconds':6.,'phase_degrees':[0,120,240],'left_hand_book_cloth_and_animation_sources_unchanged':True},indent=2));print('AUTHORED HAND/ORBS',len(plan['seeds']),'resources')
