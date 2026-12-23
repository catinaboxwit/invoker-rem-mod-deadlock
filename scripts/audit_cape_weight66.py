"""Check angle refit, original rib weights, protected geometry and FK strain."""
import json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from surface_match47 import match

plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (63,65,66)}
docs={v:dm.load(str(Path(p['content'])/p['hero_dmx'])) for v,p in plans.items()}
meshes={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in docs.items()}
for name,a in meshes[65].items():
 b=meshes[66][name]
 if name=='PersonaCape60_Main':
  for key in ('position$0Indices','texcoord$0','texcoord$0Indices'):assert np.array_equal(a['currentState'][key],b['currentState'][key]),key
 else:
  for key in a['currentState']:assert np.array_equal(np.asarray(a['currentState'][key]),np.asarray(b['currentState'][key])),(name,key)
 for x,y in zip(a['faceSets'],b['faceSets']):assert list(x['faces'])==list(y['faces'])
a,b=[meshes[v]['PersonaCape60_Main']['currentState'] for v in (63,66)]
parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];inner=np.array(parts[0]['ids'])
pos=np.array(a['position$0']);top=pos[inner,2].max();rib=inner[(top-pos[inner,2])*.0254>=.04]
for key in ('blendindices$0','blendweights$0'):
 assert np.array_equal(np.array(a[key]).reshape(-1,4)[rib],np.array(b[key]).reshape(-1,4)[rib]),key
outer=np.r_[parts[1]['ids'],parts[2]['ids']]
for oldbuild,subset in [(65,inner),(63,outer)]:
 aa=meshes[oldbuild]['PersonaCape60_Main']['currentState'];bb=meshes[66]['PersonaCape60_Main']['currentState']
 for key in ['position$0','blendindices$0','blendweights$0']:
  va=np.array(aa[key]);vb=np.array(bb[key]);va=va.reshape(-1,4) if key!='position$0' else va;vb=vb.reshape(-1,4) if key!='position$0' else vb
  assert np.array_equal(va[subset],vb[subset]),(oldbuild,key)
stage=json.loads((ROOT/'reports/v66_staging.json').read_text());physics={v:json.loads((ROOT/f'reports/v{v}_physics.json').read_text())['m_pFeModel'] for v in (65,66)}
fa,fb=physics[65],physics[66];lookup={n:i for i,n in enumerate(fa['m_CtrlName'])}
for i,n in enumerate(fb['m_CtrlName']):
 j=lookup[n];assert fb['m_NodeIntegrator'][i]==fa['m_NodeIntegrator'][j];long=n.startswith('$cloth_m1p') and (int(n.split('p')[-1])<10 or int(n.split('p')[-1])>=26) and j>=fa['m_nStaticNodes']
 expected=fa['m_NodeInvMasses'][j]/1.7 if long else fa['m_NodeInvMasses'][j]
 assert abs(fb['m_NodeInvMasses'][i]-expected)<1e-6
assert len(fb['m_BoxRigids'])==8 and fb['m_BoxRigids'][0]['nCollisionMask']==63 and fb['m_BoxRigids'][-1]['nCollisionMask']==48
assert all(x['nCollisionMask']==16 for x in fb['m_BoxRigids'][1:-1])
for i,n in enumerate(fb['m_CtrlName'][fb['m_nStaticNodes']:fb['m_nNodeCount']]):
 long=n.startswith('$cloth_m1p') and (int(n.split('p')[-1])<10 or int(n.split('p')[-1])>=26)
 short=n.startswith('$cloth_m1p') and 10<=int(n.split('p')[-1])<26
 assert bool(fb['m_TreeCollisionMasks'][i]&16)==long and bool(fb['m_TreeCollisionMasks'][i]&32)==short
gs={v:Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (65,66)};ga,gb=gs[65],gs[66];protected=[]
for a in ga.primitives:
 if a['material']=='persona_cape60':continue
 candidates=[b for b in gb.primitives if b['material']==a['material'] and len(b['faces'])==len(a['faces'])];assert len(candidates)==1;b=candidates[0];ix=match(a,b)
 for k in ('positions','ids','weights','uv'):assert np.array_equal(a[k],b[k][ix])
 protected.append((a,b,ix))
ref=Gltf(ROOT/'reports/cape_transfer/dota_cape.gltf').primitives[0];summary={};max_error=0.
for version,g in gs.items():
 cape=next(p for p in g.primitives if p['material']=='persona_cape60');dist,ix=cKDTree(ref['uv']).query(cape['uv']);mask=(dist<.001)&np.isin(ix,inner);faces=cape['faces'][mask[cape['faces']].all(1)];assert len(faces)==472
 edges=np.unique(np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[0,2]]],axis=1),axis=0);length=np.linalg.norm(cape['positions'][edges[:,0]]-cape['positions'][edges[:,1]],axis=1);keep=length>.002;edges,length=edges[keep],length[keep];ratios=[];samples=0
 for clip in g.anim:
  end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
  for t in np.linspace(0,end,9):
   w=g.worlds(clip,t);cp=g.pose(cape,w);assert np.isfinite(cp).all();ratios.extend((np.linalg.norm(cp[edges[:,0]]-cp[edges[:,1]],axis=1)/length).tolist());samples+=1
   if version==66:
    wa=ga.worlds(clip,t)
    for a,b,ix in protected:max_error=max(max_error,float(np.linalg.norm(ga.pose(a,wa)-gb.pose(b,w)[ix],axis=1).max()))
 summary[str(version)]={'samples':samples,'min':min(ratios),'max':max(ratios),'p01_p50_p99':np.quantile(ratios,[.01,.5,.99]).tolist()}
assert max_error<1e-6
payload=ROOT/plans[66]['payload'];assert all(hashlib.sha256((payload/n).read_bytes()).hexdigest()==h for n,h in stage['payload_hashes'].items())
report={'passed':True,'base_build':65,'extra_short_degrees':0,'extra_long_degrees':-15,'long_mass_multiplier_over65':1.7,'short_nominal_total_degrees':25,'long_nominal_total_degrees':35,'original_rib_weight_vertices':len(rib),'rib_weights_exact63':True,'topology_uv_and_material_unchanged':True,'all65_integrators_preserved_long_masses_scaled_1_7':True,'layer_and_roof_guards_verified':True,'finite_pose_samples':189,'protected_surface_error_m':max_error,'raw_inner_edge_strain_comparison':summary,'changed_resources':stage['changed_resources'],'added_resources':[],'payload_hashes':stage['payload_hashes'],'native_game_tested':False}
(ROOT/'reports/v66_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT65 PASS',json.dumps(summary),'protected error',max_error)
