"""Controlled cape-versus-shirt comparison across clothing-history builds."""
import sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from scipy.spatial import cKDTree
from triangle_contacts49 import crossing_pairs
name='models/heroes_wip/familiar/familiar_wip.vmdl_c';same=(ROOT/'staging/v44_compiled'/name).read_bytes()==(ROOT/'staging/v45_compiled'/name).read_bytes();print('HERO44_EQUALS45',same,flush=True)
files={44:'v44_review_book',46:'v46_clothing',50:'v50_garments',56:'v56_garments'};gs={v:Gltf(ROOT/f'assets/compiled_review/{f}.gltf') for v,f in files.items()};cg=gs[44];cape=next(p for p in cg.primitives if p['material']=='invoker_kid_cape');ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');cp=next(p for p in ref.primitives if p['material']=='invoker_kid_cape');lab=np.full(len(cp['positions']),-1)
for ci,c in enumerate(json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())):lab[c['ids']]=ci
_,ix=cKDTree(np.c_[cp['positions']*.1,cp['uv']*10]).query(np.c_[cape['positions']*.1,cape['uv']*10]);labels=lab[ix];parts={'long':cape['faces'][np.isin(labels[cape['faces']],[3,4]).all(1)&(cape['positions'][cape['faces'],1].max(1)<.77)],'drape':cape['faces'][(labels[cape['faces']]==2).all(1)]};rows=[]
for version,g in gs.items():
 body=next(p for p in g.primitives if p['material']=='invoker_kid_body');torso=body['faces'][((body['positions'][body['faces'],1]>.30)&(body['positions'][body['faces'],1]<.90)).all(1)&(body['positions'][body['faces'],2].mean(1)<0)]
 for clip in ('weapon_stand_idle','weapon_run_n','double_jump','out_of_combat_stand_idle','weapon_to_occ_idle'):
  end=min(max(float(cg.acc(s['input'])[-1,0]) for s in cg.anim[clip]['samplers']),max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers']))
  for t in np.linspace(0,end,5):
   cpoints=cg.pose(cape,cg.worlds(clip,t));bpoints=g.pose(body,g.worlds(clip,t));bt=BVHTree.FromPolygons(bpoints.tolist(),torso.tolist(),all_triangles=True);row={'version':version,'clip':clip,'time':float(t)}
   for label,faces in parts.items():
    ct=BVHTree.FromPolygons(cpoints.tolist(),faces.tolist(),all_triangles=True);pairs=crossing_pairs(cpoints,faces,bpoints,torso,ct.overlap(bt));row[label+'_crossing_cape_triangles']=len({i for i,j in pairs});row[label+'_body_triangles']=len({j for i,j in pairs})
   rows.append(row)
 summary={k:sum(row[k] for row in rows if row['version']==version) for k in ('long_crossing_cape_triangles','drape_crossing_cape_triangles')};print('BODY',version,summary,flush=True)
report={'hero44_byte_identical45':same,'cape_always44_in_all_comparisons':True,'native_cloth_simulated':False,'samples':rows,'summary':{str(v):{k:sum(row[k] for row in rows if row['version']==v) for k in ('long_crossing_cape_triangles','drape_crossing_cape_triangles')} for v in gs}};(ROOT/'reports/v57_clothing_history.json').write_text(json.dumps(report,indent=2))
