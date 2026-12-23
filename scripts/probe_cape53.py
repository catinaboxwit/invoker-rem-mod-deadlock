import json,sys,collections
import numpy as np
from runtime_common import ROOT,parse_kv3,walk
from pathlib import Path
from cloth_pose46 import Gltf
p=json.loads((ROOT/'config/runtime_v52_plan.json').read_text());doc=parse_kv3((Path(p['content'])/p['hero_model']).read_text())
for n in walk(doc):
 if n.get('_class')=='ClothChain' and ('bow' in n.get('name','') or 'cape' in n.get('name','')):print('CHAIN',n.get('name'),json.dumps(n.get('chain',{}).get('joints',[])))
g=Gltf(ROOT/'assets/compiled_review/v52_garments.gltf');part=next(q for q in g.primitives if q['material']=='invoker_kid_cape');jn=[g.nodes[j]['name'] for j in part['joints']]
print('MATERIALS',[(m['name'],m.get('doubleSided'),m.get('normalTexture')) for m in g.g['materials']])
print('BOW WEIGHTS',collections.Counter(jn[int(j)] for i in part['used'] for j,w in zip(part['ids'][i],part['weights'][i]) if w>.01 and 'bow' in jn[int(j)]))
comp=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());r=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');rp=next(q for q in r.primitives if q['material']=='invoker_kid_cape')
for i,c in enumerate(comp):
 ids=c['ids'];cnt=collections.Counter()
 for j in ids:
  for b,w in zip(rp['ids'][j],rp['weights'][j]):
   if w>.05:cnt[r.nodes[rp['joints'][int(b)]]['name']]+=1
 print('COMP',i,len(ids),'bounds',rp['positions'][ids].min(0),rp['positions'][ids].max(0),'bones',cnt.most_common(6))
fe=json.loads((ROOT/'reports/v52_physics.json').read_text())['m_pFeModel']
for k in ('m_CtrlName','m_CollisionSpheres','m_CollisionPlanes','m_CollisionCapsules','m_TaperedCapsuleStretches','m_TaperedCapsuleRigidStretches','m_NodeCollisionRadii','m_NodeIntegrator','m_AnimStrayRadii'):
 v=fe.get(k);print('PHYS',k,len(v) if v is not None else None)
 if k=='m_CtrlName':print([(i,n) for i,n in enumerate(v) if 'bow' in n])
