import json,hashlib,numpy as np
from pathlib import Path
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
p=json.loads((ROOT/'config/runtime_v58_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());cfg=json.loads((ROOT/'reports/v58_source.json').read_text());allowed=set(cfg['changed_cape_vertices']);a=dm.load(str(Path(old['content'])/old['hero_dmx']));b=dm.load(str(Path(p['content'])/p['hero_dmx']));ma={e.name:e for e in a.elements if e.type=='DmeMesh'};mb={e.name:e for e in b.elements if e.type=='DmeMesh'}
for n,m in ma.items():
 for k in m['currentState'].keys():
  aa,bb=np.array(m['currentState'][k]),np.array(mb[n]['currentState'][k])
  if n=='Invoker_Cape' and k in ('position$0','blendindices$0','blendweights$0'):
   dim=3 if k=='position$0' else 4;assert set(np.flatnonzero(np.any(aa.reshape(-1,dim)!=bb.reshape(-1,dim),axis=1)))<=allowed
  elif n=='Invoker_Cape' and k=='normal$0':continue
  else:assert np.array_equal(aa,bb),(n,k)
 for fa,fb in zip(m['faceSets'],mb[n]['faceSets']):assert list(fa['faces'])==list(fb['faces'])
v=mb['Invoker_Cape']['currentState'];ns=[j.name for j in next(e for e in b.elements if e.type=='DmeModel')['jointList']];pts=np.array(v['position$0'])*.0254;ids=np.array(v['blendindices$0']).reshape(-1,4);weights=np.array(v['blendweights$0']).reshape(-1,4)
for i in allowed:
 if pts[i,2]<=.74:assert all(ns[j].startswith('iv_cloth_cape_') for j,w in zip(ids[i],weights[i]) if w>1e-6)
for c in range(5):assert all(cfg['controls_after_m'][f'iv_cloth_cape_{c}_{k+1}'][0]<cfg['controls_after_m'][f'iv_cloth_cape_{c}_{k}'][0] for k in range(3))
sa=json.loads((ROOT/'reports/v57_model.json').read_text())['m_modelSkeleton'];sb=json.loads((ROOT/'reports/v58_model.json').read_text())['m_modelSkeleton'];assert sa['m_boneName']==sb['m_boneName'] and sa['m_nParent']==sb['m_nParent']
for i,n in enumerate(sa['m_boneName']):
 if n.startswith('iv_cloth_cape_'):continue
 for k in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):assert np.allclose(sa[k][i],sb[k][i],atol=1e-4,rtol=0),(n,k)
g=Gltf(ROOT/'assets/compiled_review/v58_garments.gltf');checks=0
for clip in g.anim:
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in (0,end*.5,end):
  w=g.worlds(clip,t)
  for q in g.primitives:assert np.isfinite(g.pose(q,w)).all()
  checks+=1
payload=ROOT/p['payload'];base=ROOT/p['base'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};changed=sorted(n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes());report={'passed':True,'changed_cape_source_vertices':len(allowed),'all_other_meshes_exact57':True,'continuous_existing_chains':5,'no_torso_weights_below_source_height_m':.74,'finite_pose_samples':checks,'new_bones':0,'skeleton_names_parents_exact57':True,'changed_resources':changed,'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed},'native_game_tested':False};(ROOT/'reports/v58_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT58 PASS',report)
