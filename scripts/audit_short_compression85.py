"""Demonstrate a legal old-cage collapse rejected by new short link limits."""
import json
import numpy as np
from runtime_common import ROOT
old=json.loads((ROOT/'reports/v83_physics.json').read_text())['m_pFeModel'];new=json.loads((ROOT/'reports/v85_physics.json').read_text())['m_pFeModel'];names=old['m_CtrlName'];p=np.array(old['m_InitPose'])[:,:3];q=p.copy();index={n:i for i,n in enumerate(names)};short=[]
for slots,anchor_slots in [(range(10,18),(10,13)),(range(18,26),(18,21))]:
 a,b=[p[index[f'$cloth_m1p{k}']] for k in anchor_slots];axis=(b-a)/np.linalg.norm(b-a)
 for k in slots:
  i=index[f'$cloth_m1p{k}'];v=p[i]-a;along=axis*(v@axis);q[i]=a+along+.8*(v-along);short.append(i)
assert np.allclose(q[:old['m_nStaticNodes']],p[:old['m_nStaticNodes']],atol=1e-9)
patch=json.loads((ROOT/'reports/build85/physics_patch.json').read_text());selected=[r['scalar_rod'] for r in patch['short_links']];old_bad=[];new_bad=[]
for i in selected:
 a,b=old['m_Rods'][i]['nNode'];distance=float(np.linalg.norm(q[a]-q[b]));r=old['m_Rods'][i];s=new['m_Rods'][i]
 if distance<r['flMinDist']-2e-6 or distance>r['flMaxDist']+2e-6:old_bad.append(i)
 if distance<s['flMinDist']-2e-6 or distance>s['flMaxDist']+2e-6:new_bad.append(i)
assert not old_bad and new_bad
dynamic=[i for i in short if i>=old['m_nStaticNodes']];report={'synthetic_test_not_native_simulation':True,'deformation':'20% contraction perpendicular to each fixed upper anchor line; fixed anchors unchanged','old_limits_accept_collapse':True,'new_links_rejecting_collapse':len(new_bad),'maximum_upward_movement_cm':float((q[dynamic,2]-p[dynamic,2]).max()*2.54),'long_and_other_points_unchanged':True,'native_periodic_trigger_confirmed':False};(ROOT/'reports/build85/compression_validation.json').write_text(json.dumps(report,indent=2));audit=json.loads((ROOT/'reports/v85_content_audit.json').read_text());audit['compression_validation']=report;(ROOT/'reports/v85_content_audit.json').write_text(json.dumps(audit,indent=2));print('COMPRESSION85 old permits',report['maximum_upward_movement_cm'],'cm upward collapse; new',len(new_bad),'links reject it; not FE simulation')
