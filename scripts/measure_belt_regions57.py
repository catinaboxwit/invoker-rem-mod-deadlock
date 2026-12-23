import sys,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from surface_match47 import match
from triangle_contacts49 import crossing_pairs
from belt_surface_pose57 import BeltSurface
ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf').primitives[0];cmps=json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text());rows=[]
for ver in (56,57):
 g=Gltf(ROOT/f'assets/compiled_review/v{ver}_garments.gltf');solver=None;body=g.primitives[0];belt=g.primitives[-2];mapping=match(ref,body);faces={}
 for label,ci in [('shirt',0),('pants',1)]:
  mask=np.zeros(len(body['positions']),bool);mask[mapping[cmps[ci]['ids']]]=True;faces[label]=body['faces'][mask[body['faces']].all(1)]
 for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','ability_stand_cast','out_of_combat_stand_idle'):
  end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
  for t in np.linspace(0,end,3):
   w=g.worlds(clip,t);w=solver.apply(w) if solver else w;bp=g.pose(body,w);lp=g.pose(belt,w);lt=BVHTree.FromPolygons(lp.tolist(),belt['faces'].tolist(),all_triangles=True);row={'version':ver,'clip':clip,'time':float(t)}
   for label,fs in faces.items():
    bt=BVHTree.FromPolygons(bp.tolist(),fs.tolist(),all_triangles=True);hits=crossing_pairs(bp,fs,lp,belt['faces'],bt.overlap(lt));row[label]=len({j for i,j in hits})
   rows.append(row)
 print('REGIONS',ver,{k:sum(r[k] for r in rows if r['version']==ver) for k in faces},flush=True)
(ROOT/'reports/v57_belt_regions.json').write_text(json.dumps({'samples':rows,'native_game_tested':False},indent=2))
