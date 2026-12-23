"""Minimum rear leather clearance after restoring the shirt's natural field."""
import sys,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from surface_match47 import match
from triangle_contacts49 import crossing_pairs
from scipy.spatial import cKDTree
from v23_native import dm
g=Gltf(ROOT/'assets/compiled_review/v57_garments.gltf');body=g.primitives[0];belt=g.primitives[-2];ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf').primitives[0];mapping=match(ref,body);comp=json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text());faces={}
for label,ci in [('shirt',0),('pants',1)]:
 mask=np.zeros(len(body['positions']),bool);mask[mapping[comp[ci]['ids']]]=True;faces[label]=body['faces'][mask[body['faces']].all(1)]
p=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());doc=dm.load(str(Path(p['content'])/p['belt_dmx']));v=next(e for e in doc.elements if e.type=='DmeMesh' and e.name=='Leather_Belt50')['currentState'];raw=np.array(v['position$0']);source=raw[:,[0,2,1]]*np.array([1,1,-1])*.0254;dist,sourceid=cKDTree(source).query(belt['positions']);selected=np.isin(sourceid,json.loads((ROOT/'config/v57_rear_shirt.json').read_text())['rear_belt_positions'])&(dist<2e-5);w=g.worlds('weapon_stand_idle',0);m=w[belt['joints']]@belt['bind'];sm=np.einsum('vi,vijk->vjk',belt['weights'],m[belt['ids']]);stand=g.pose(belt,w);center=stand[belt['used']].mean(0);radial=stand-center;radial[:,1]=0;radial/=np.maximum(1e-9,np.linalg.norm(radial,axis=1))[:,None];direction=np.einsum('vij,vj->vi',np.linalg.inv(sm[:,:3,:3]),radial);direction[~selected]=0;bank=[]
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','ability_stand_cast','out_of_combat_stand_idle'):
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in np.linspace(0,end,3):
  w=g.worlds(clip,t);pts=g.pose(body,w);trees={k:BVHTree.FromPolygons(pts.tolist(),fs.tolist(),all_triangles=True) for k,fs in faces.items()};m=w[belt['joints']]@belt['bind'];mat=np.einsum('vi,vijk->vjk',belt['weights'],m[belt['ids']]);bank.append((clip,float(t),pts,trees,mat))
rows=[]
for margin in (0,.002,.004,.006,.008,.010,.012,.015,.020):
 rest=belt['positions']+direction*margin;sumhits={'shirt':0,'pants':0};perpose=[]
 for clip,t,bp,trees,mat in bank:
  pts=np.einsum('vij,vj->vi',mat,np.c_[rest,np.ones(len(rest))])[:,:3];bt=BVHTree.FromPolygons(pts.tolist(),belt['faces'].tolist(),all_triangles=True);row={'clip':clip,'time':t}
  for label,fs in faces.items():
   hits=crossing_pairs(bp,fs,pts,belt['faces'],trees[label].overlap(bt));n=len({j for i,j in hits});sumhits[label]+=n;row[label]=n
  perpose.append(row)
 row={'additional_rear_margin_m':margin,**sumhits,'samples':perpose};rows.append(row);print('MARGIN',margin,sumhits,flush=True)
best=next((r for r in rows if r['shirt']==0 and r['pants']<=424),None);(ROOT/'reports/v57_rear_belt_fit.json').write_text(json.dumps({'trials':rows,'best':best,'compiled_source_hash':__import__('hashlib').sha256((ROOT/p['payload']/(p['hero_model']+'_c')).read_bytes()).hexdigest()},indent=2));print('BEST MARGIN',None if best is None else best['additional_rear_margin_m'],flush=True)
