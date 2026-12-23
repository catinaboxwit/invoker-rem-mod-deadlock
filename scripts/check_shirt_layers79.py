import json
import numpy as np
from runtime_common import ROOT
from cloth_pose46 import Gltf
from surface_match47 import match
from measure_rear_clearance76 import prepare,rear_depth
from measure_back_pocket78 import CLIPS
from cape_support75 import constrained_worlds
g,body,cape,_,regions,frame=prepare(79);old=next(x for x in Gltf(ROOT/'assets/compiled_review/v77_garments.gltf').primitives if x['material']=='invoker_kid_body' and len(x['positions'])>2000);mapping=match(old,body);ids=json.loads((ROOT/'reports/upper_back78_analysis.json').read_text())['compiled_vertex_ids'];mask=np.zeros(len(old['positions']),bool);mask[ids]=True;faces=mapping[old['faces'][mask[old['faces']].all(1)]];rows=[]
for clip,time in CLIPS:
 world=constrained_worlds(g,clip,time);a=frame@g.rest[g.names['spine_3']]@np.linalg.inv(world[g.names['spine_3']]);bb=(a@np.c_[g.pose(body,world),np.ones(len(body['positions']))].T).T[:,:3];cc=(a@np.c_[g.pose(cape,world),np.ones(len(cape['positions']))].T).T[:,:3];ff=np.r_[*[cape['faces'][ix] for ix in regions.values()]];points=np.r_[cc[np.unique(ff)],cc[ff].mean(1)];depth=rear_depth(bb[faces],points);hit=np.isfinite(depth);gap=depth[hit]-points[hit,0];rows.append({'clip':clip,'samples':int(hit.sum()),'penetrating':int((gap<0).sum()),'minimum_cm':float(gap.min()*100)})
report={'actual_upper_back_patch_only':True,'native_cloth_simulated':False,'rows':rows};(ROOT/'reports/build79/upper_back_clearance.json').write_text(json.dumps(report,indent=2));print(json.dumps(rows,indent=2))
