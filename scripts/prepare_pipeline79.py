from pathlib import Path
root=Path(__file__).resolve().parents[1]
for kind in ('compile','export','review'):
 text=(root/f'scripts/{kind}_cape_lengths78.py').read_text().replace('v78','v79').replace('build78','build79')
 (root/f'scripts/{kind}_cape_lengths79.py').write_text(text)
s=(root/'scripts/stage_cape_lengths77.py').read_text().replace('v77','v79').replace('build77','build79')
a=s.index('# A dedicated bit64');b=s.index("targets[('m_pFeModel','m_nExtraIterations')]")
s=s[:a]+'''# Preserve named node masks, adding a private bit for the rear bow only.
static=fe['m_nStaticNodes'];leaves=fe['m_nNodeCount']-static;masks=list(fe['m_TreeCollisionMasks'])
for i,n in enumerate(fe['m_CtrlName'][static:fe['m_nNodeCount']]):
 j=bn[n]-bf['m_nStaticNodes'];value=bf['m_TreeCollisionMasks'][j];masks[i]=(value|128) if n.startswith('$cloth_m0p') else (value&~128)
for i,row in enumerate(fe['m_TreeChildren']):masks[leaves+i]=masks[row['nChild'][0]]|masks[row['nChild'][1]]
for i,value in enumerate(masks):targets[('m_pFeModel','m_TreeCollisionMasks',i)]=value
baseplan=json.loads((ROOT/'config/runtime_v78_plan.json').read_text());base_doc=parse_kv3((Path(baseplan['content'])/baseplan['hero_model']).read_text())
from runtime_common import walk
boxnames=[n['name'] for n in walk(base_doc) if n.get('_class')=='ClothShapeBox'];kept=[i for i,n in enumerate(boxnames) if not n.startswith('inner64_barrier_')]
assert len(fe['m_BoxRigids'])==len(kept)
for i,j in enumerate(kept):
 box,oldbox=fe['m_BoxRigids'][i],bf['m_BoxRigids'][j]
 assert np.allclose(box['tmFrame2'],oldbox['tmFrame2'],atol=5e-5) and np.allclose(box['vSize'],oldbox['vSize'],atol=5e-5)
 targets[('m_pFeModel','m_BoxRigids',i,'nCollisionMask')]=oldbox['nCollisionMask']
guards=json.loads((ROOT/'reports/build79/authoring.json').read_text())['guards'];oldcaps=bf['m_TaperedCapsuleRigids'];assert len(fe['m_TaperedCapsuleRigids'])==len(oldcaps)+len(guards)
for i,cap in enumerate(fe['m_TaperedCapsuleRigids']):
 if i<len(oldcaps):
  for key in ('vSphere','nNode'):assert np.allclose(cap[key],oldcaps[i][key],atol=5e-5),key
 targets[('m_pFeModel','m_TaperedCapsuleRigids',i,'nCollisionMask')]=oldcaps[i]['nCollisionMask'] if i<len(oldcaps) else guards[i-len(oldcaps)]['mask']

'''+s[b:]
s=s.replace("'base_build': 75","'base_build': 78").replace("'base_build': 77","'base_build': 78")
(root/'scripts/stage_cape_lengths79.py').write_text(s)
