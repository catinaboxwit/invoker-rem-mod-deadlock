import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from inspect_secondary_motion import read;from runtime_common import parse_kv3
p=json.loads(Path('config/runtime_v22_plan.json').read_text());g=Path(p['game']);out={}
for n in ['particles/invoker_rem/hand22/quas_orbit.vpcf','particles/invoker_rem/hand22/quas_model.vpcf','particles/invoker_rem/hand22/hand_orbit.vpcf','particles/invoker_rem/hand22/quas_orb_light.vpcf','models/invoker_rem/hand22/orb_quas.vmdl',p['hero_model']]:
 d=read(g/(n+'_c'),'DATA');out[n]=d
Path('reports/v22_compiled_orbit_inspect.json').write_text(json.dumps(out,indent=2))
for n,d in out.items():
 if 'm_Operators' in d:print(n,json.dumps({'ops':d.get('m_Operators'),'init':d.get('m_Initializers'),'renderers':d.get('m_Renderers')})[:2400])
 if 'm_modelInfo' in d:print(n,'metadata',str(parse_kv3(d['m_modelInfo']['m_keyValueText']))[:1600])
print('saved')
