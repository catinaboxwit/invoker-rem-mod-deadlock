"""Prove cape restoration against44 and protect the remaining55 character."""
import json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,walk
from v23_native import dm
from cloth_pose46 import Gltf
from inspect_secondary_motion import read
from book_orientation_v44 import token
p=json.loads((ROOT/'config/runtime_v56_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v55_plan.json').read_text());ref=json.loads((ROOT/'config/runtime_v44_plan.json').read_text());cfg=json.loads((ROOT/'config/v56_cape44.json').read_text());docs={v:dm.load(str(Path(plan['content'])/plan['hero_dmx'])) for v,plan in [(44,ref),(55,old),(56,p)]};meshes={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in docs.items()};names={v:[j.name for j in next(e for e in d.elements if e.type=='DmeModel')['jointList']] for v,d in docs.items()};ribbon=set(cfg['ribbon_compatibility_vertices'])
for name,m in meshes[56].items():
 a=meshes[55][name]['currentState'];b=m['currentState'];selected=set(cfg['restored_source_positions'].get(name,[]));allowed=selected|(ribbon if name=='Invoker_Shoulder' else set())
 for key in a.keys():
  if key in ('position$0','blendweights$0','blendindices$0'):
   dim=3 if key=='position$0' else int(a['jointCount']);aa=np.array(a[key]).reshape(-1,dim);bb=np.array(b[key]).reshape(-1,dim);changed=set(np.flatnonzero(np.any(aa!=bb,axis=1)));assert changed<=allowed,(name,key,len(changed-allowed))
  elif key=='normal$0' and selected:
   ni=np.array(b['normal$0Indices']);pi=np.array(b['position$0Indices']);allowednorm=set(ni[np.isin(pi,list(selected))]);changed=set(np.flatnonzero(np.any(np.array(a[key])!=np.array(b[key]),axis=1)));assert changed<=allowednorm
  else:assert np.array_equal(np.array(a[key]),np.array(b[key])),(name,key)
 for aa,bb in zip(meshes[55][name]['faceSets'],m['faceSets']):assert list(aa['faces'])==list(bb['faces'])
 if selected:
  r=meshes[44][name]['currentState'];ids=sorted(selected);assert np.array_equal(np.array(r['position$0'])[ids],np.array(b['position$0'])[ids]);assert np.array_equal(np.array(r['blendweights$0']).reshape(-1,4)[ids],np.array(b['blendweights$0']).reshape(-1,4)[ids]);ri=np.array(r['blendindices$0']).reshape(-1,4)[ids];bi=np.array(b['blendindices$0']).reshape(-1,4)[ids];assert np.array_equal(np.array(names[44])[ri],np.array(names[56])[bi]);ni=np.array(b['normal$0Indices']);pi=np.array(b['position$0Indices']);normalids=np.unique(ni[np.isin(pi,ids)]);assert np.array_equal(np.array(r['normal$0'])[normalids],np.array(b['normal$0'])[normalids])
# Native cape chain integration/masses match the old compiled44 controls.
path=ROOT/p['payload']/(p['hero_model']+'_c');phy=read(path,'PHYS')['m_pFeModel'];oldphy=read(ROOT/'staging/v44_compiled'/(p['hero_model']+'_c'),'PHYS')['m_pFeModel'];capecontrols=[]
for i,n in enumerate(phy['m_CtrlName']):
 if any(s in n for s in ('iv_cloth_cape_','iv_cloth_dota_cape_collar_')):
  j=oldphy['m_CtrlName'].index(n);assert phy['m_NodeIntegrator'][i]==oldphy['m_NodeIntegrator'][j],n;assert abs(phy['m_NodeInvMasses'][i]-oldphy['m_NodeInvMasses'][j])<1e-5,n;capecontrols.append(n)
assert not any(n.startswith('iv_cape_surface49_') for n in phy['m_CtrlName'])
g=Gltf(ROOT/'assets/compiled_review/v56_garments.gltf');g44=Gltf(ROOT/'assets/compiled_review/v44_review_book.gltf');q=next(q for q in g.primitives if q['material']=='invoker_kid_cape');q44=next(q for q in g44.primitives if q['material']=='invoker_kid_cape');dist,ix=cKDTree(np.c_[q44['positions'],q44['uv']*10]).query(np.c_[q['positions'],q['uv']*10]);rp=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');rpart=next(q for q in rp.primitives if q['material']=='invoker_kid_cape');lab=np.full(len(rpart['positions']),-1)
for ci,c in enumerate(json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())):lab[c['ids']]=ci
_,refix=cKDTree(np.c_[rpart['positions']*.1,rpart['uv']*10]).query(np.c_[q['positions']*.1,q['uv']*10]);use=np.intersect1d(q['used'],np.flatnonzero(np.isin(lab[refix],[0,1,2,3,4])));assert max(dist[use])<2e-5;poseerrors=[]
for clip in g44.anim:
 end=min(max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers']),max(float(g44.acc(s['input'])[-1,0]) for s in g44.anim[clip]['samplers']))
 for t in np.linspace(0,end,5):
  err=float(np.linalg.norm(g.pose(q,g.worlds(clip,t))[use]-g44.pose(q44,g44.worlds(clip,t))[ix[use]],axis=1).max());assert err<3e-5,(clip,t,err);poseerrors.append(err)
for clip in g.anim:
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in (0,end*.5,end):
  w=g.worlds(clip,t)
  for part in g.primitives:assert np.isfinite(g.pose(part,w)).all()
base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['hero_model']+'_c';ma=read(base/name,'MDAT');mb=read(payload/name,'MDAT');assert ma['m_attachments']==mb['m_attachments']
modelnew=read(payload/name,'DATA');modelold=json.loads((ROOT/'reports/v55_model.json').read_text());oldmeta=parse_kv3(modelold['m_modelInfo']['m_keyValueText']);newmeta=parse_kv3(modelnew['m_modelInfo']['m_keyValueText']);hashes={token(n) for n in modelnew['m_modelSkeleton']['m_boneName'] if n.startswith(('iv_cape_surface49_','iv_cape_frame49'))};retained=[c for c in oldmeta['BoneConstraintList'] if not any(s.get('m_nBoneHash') in hashes for s in c.get('m_slaves',[]))];assert len(oldmeta['BoneConstraintList'])-len(retained)==89;oldmeta['BoneConstraintList']=retained;assert oldmeta==newmeta
phys55=json.loads((ROOT/'reports/v55_physics.json').read_text())['m_pFeModel']
for i,n in enumerate(phy['m_CtrlName']):
 if n in phys55['m_CtrlName'] and not any(s in n for s in ('iv_cloth_cape_','iv_cloth_dota_cape_collar_')):assert abs(phy['m_NodeInvMasses'][i]-phys55['m_NodeInvMasses'][phys55['m_CtrlName'].index(n)])<1e-5,n
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};changed=sorted(n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes());report={'passed':True,'source_cape_positions_weights_normals_exact44':True,'restored_source_positions':{n:len(ids) for n,ids in cfg['restored_source_positions'].items()},'other_source_changes_only_ribbon_compatibility':True,'ribbon_idle_preservation_error_m':cfg['ribbon_idle_preservation_max_error_m'],'cape_native_integrators_masses_match44_controls':len(capecontrols),'compiled_cape_pose_comparisons_to44':len(poseerrors),'maximum_compiled_cape_pose_error_m':max(poseerrors),'all_21_clips_finite':True,'attachments_exact55':True,'changed_resources':changed,'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed},'unchanged_resources':len(owned)-len(changed),'native_game_tested':False};(ROOT/'reports/v56_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT56 PASS',len(capecontrols),'original physical controls;',len(poseerrors),'cape pose comparisons, max error',max(poseerrors))

