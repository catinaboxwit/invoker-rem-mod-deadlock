"""Measure visibility against the original upper-back patch, not the moving waist."""
import copy,json
import numpy as np
from runtime_common import ROOT
from measure_rear_clearance76 import prepare,rear_depth
from cape_support75 import constrained_worlds
from back_pocket78 import deform
CLIPS=[('weapon_stand_idle',0),('weapon_run_s',5/30),('weapon_run_n',5/30),('weapon_crouch_idle',0),('ability_stand_cast',10/30),('melee_quick_1',7/30),('out_of_combat_stand_idle',0)]
def candidate_search():
 g,body,cape,faces,regions,frame=prepare(77);native=(frame@np.c_[body['positions'],np.ones(len(body['positions']))].T).T[:,:3];reference=json.loads((ROOT/'reports/upper_back78_analysis.json').read_text());mask=np.zeros(len(native),bool);mask[reference['compiled_vertex_ids']]=True;faces=faces[mask[faces].all(1)];bank=[]
 for clip,time in CLIPS:
  world=constrained_worlds(g,clip,time);a=frame@g.rest[g.names['spine_3']]@np.linalg.inv(world[g.names['spine_3']]);cc=(a@np.c_[g.pose(cape,world),np.ones(len(cape['positions']))].T).T[:,:3];ff=np.r_[*[cape['faces'][ix] for ix in regions.values()]];samples=np.r_[cc[np.unique(ff)],cc[ff].mean(1)];bank.append((clip,world,a,samples))
 results=[]
 torso=np.array([g.nodes[j]['name'] in ('pelvis','spine_0','spine_1','spine_2','spine_3','neck_0') for j in body['joints']]);support=(torso[body['ids']]*body['weights']).sum(1)
 for depth in [0,.05,.06,.07,.08,.09]:
  part=copy.copy(body);p=deform(native,depth,support);part['positions']=(np.linalg.inv(frame)@np.c_[p,np.ones(len(p))].T).T[:,:3];rows=[]
  for clip,world,a,points in bank:
   bb=(a@np.c_[g.pose(part,world),np.ones(len(native))].T).T[:,:3];rear=rear_depth(bb[faces],points);hit=np.isfinite(rear);gap=rear[hit]-points[hit,0];rows.append({'clip':clip,'covered_samples':int(hit.sum()),'penetrating':int((gap<0).sum()),'minimum_cm':float(gap.min()*100)})
  result={'maximum_recess_cm':depth*100,'minimum_cm':min(r['minimum_cm'] for r in rows),'penetrating_samples':sum(r['penetrating'] for r in rows),'rows':rows};results.append(result);print(depth,result['minimum_cm'],result['penetrating_samples'],flush=True)
 (ROOT/'reports/back_pocket78_local_search.json').write_text(json.dumps({'region':'actual upper-back shirt triangles by rest topology;7poses; cape vertices/centroids','candidates':results},indent=2));return results
if __name__=='__main__':candidate_search()
