import json
import numpy as np
from runtime_common import ROOT
f=json.loads((ROOT/'reports/v80_physics.json').read_text())['m_pFeModel'];guards=json.loads((ROOT/'reports/build80/authoring.json').read_text())['guards'];static=f['m_nStaticNodes'];rows=[]
for i in range(static,f['m_nNodeCount']):
 name=f['m_CtrlName'][i]
 if not name.startswith(('$cloth_m0p','$cloth_m1p')):continue
 mask=f['m_TreeCollisionMasks'][i-static];p=np.array(f['m_InitPose'][i][:3])*.0254;radius=f['m_NodeCollisionRadii'][i-static]*.0254;distances=[]
 for guard in guards:
  if not mask&guard['mask']:continue
  a,b=np.array(guard['native_endpoints_m']);edge=b-a;t=np.clip((p-a)@edge/(edge@edge),0,1);distances.append((float(np.linalg.norm(p-(a+t*edge))-radius-guard['radius_m']),guard['name']))
 gap,guard=min(distances);rows.append({'node':name,'closest_guard':guard,'clearance_cm':gap*100})
report={'native_cloth_simulated':False,'rear_dynamic_nodes':len(rows),'initial_separator_penetrations':[r for r in rows if r['clearance_cm']<0],'minimum_clearance_cm':min(r['clearance_cm'] for r in rows),'nodes':rows};(ROOT/'reports/build80/guard_rest_clearance.json').write_text(json.dumps(report,indent=2));print('GUARD_REST79',report['minimum_clearance_cm'],'cm',len(report['initial_separator_penetrations']),'penetrations')
