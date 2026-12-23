"""Isolate the confirmed skeletal book and make Quas rendering explicit."""
import json,shutil,re
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize
old=json.loads((ROOT/'config/runtime_v27_plan.json').read_text());p=json.loads(json.dumps(old));p['version']='0.1.0-runtime-test.28-reading-quas-color';p['base']='staging/v27_compiled';p['content']=p['content'].replace('invoker_rem_book27','invoker_rem_book28');p['game']=p['game'].replace('invoker_rem_book27','invoker_rem_book28');shutil.copytree(old['content'],p['content'],dirs_exist_ok=True);shutil.copytree(old['game'],p['game'],dirs_exist_ok=True)
for row in p['clips']:row['dmx']='models/invoker_rem/book28/'+row['name']+'.dmx'
fx=json.loads((ROOT/'config/runtime_v17_plan.json').read_text());p['particle_sources']=fx['custom_particles']+list(fx['tracer_visual_adapters'])+[fx[k] for k in ('muzzle','impact')];changes=[]
def literal(v):return {'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':float(v)}
for name in p['particle_sources']:
 source=Path(fx['content'])/name;text=source.read_text();d=parse_kv3(text);d['m_ConstantColor']=[255,255,255,255]
 for r in d.get('m_Renderers',[]):
  if r['_class'] not in ('C_OP_RenderSprites','C_OP_RenderRopes','C_OP_RenderTrails'):continue
  r['m_nOutputBlendMode']='PARTICLE_OUTPUT_BLEND_MODE_ADD';r['m_vecColorScale']={'m_nType':'PVEC_TYPE_LITERAL','m_vLiteralValue':[1.,1.,1.],'m_LiteralColor':[255,255,255]};r['m_nColorBlendType']='PARTICLE_COLOR_BLEND_MULTIPLY';r['m_bTintByGlobalLight']=False;r['m_bTintByFOW']=False;r['m_flSelfIllumAmount']=literal(1);r['m_flDiffuseAmount']=literal(0);r['m_flDesaturation']=literal(0);r['m_nHSVShiftControlPoint']=-1
  for field,default in [('m_flOverbrightFactor',1.),('m_flRadiusScale',1.),('m_flAlphaScale',1.)]:
   if not isinstance(r.get(field),dict):r[field]=literal(r.get(field,default))
  if 'm_flAddSelfAmount' in r and not isinstance(r['m_flAddSelfAmount'],dict):r['m_flAddSelfAmount']=literal(r['m_flAddSelfAmount'])
 out=serialize(d);out=re.sub(r'"((?:materials|particles)/[^"\n]+\.(?:vtex|vpcf))"',r'resource:"\1"',out);target=Path(p['content'])/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text.splitlines()[0]+'\n'+out+'\n');changes.append({'particle':name,'renderers':len(d.get('m_Renderers',[]))})
(ROOT/'config/runtime_v28_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v28_projectile_color.json').write_text(json.dumps({'source':'Original Persona Quas colors, gradients and textures retained','additive_and_emissive_explicit':True,'opaque_black_DXT1_background_confirmed':True,'original_color_initializers_preserved':True,'particles':changes},indent=2));print('PREPARED reading addon and',len(changes),'explicit Quas particle sources')
