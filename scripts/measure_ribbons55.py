"""Triangle intersections below sewn roots, offline approximation only."""
import sys,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from scipy.spatial import cKDTree
from preview_surface_cloth51 import settle
from preview_ribbons53 import project
from triangle_contacts49 import crossing_pairs
ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');rp=next(p for p in ref.primitives if p['material']=='invoker_kid_cape');labels=np.full(len(rp['positions']),-1)
for ci,c in enumerate(json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())):labels[c['ids']]=ci
rows=[r for r in json.loads((ROOT/'reports/v55_ribbon_contacts.json').read_text())['samples'] if r['version']==53] if '--after-only' in sys.argv else []
for version in ([55] if '--after-only' in sys.argv else (53,55)):
 g=Gltf(ROOT/f'assets/compiled_review/v{version}_garments.gltf');p=next(p for p in g.primitives if p['material']=='invoker_kid_cape');_,ix=cKDTree(np.c_[rp['positions']*.1,rp['uv']*10]).query(np.c_[p['positions']*.1,p['uv']*10]);lab=labels[ix];rf=p['faces'][np.isin(lab[p['faces']],[11,12]).all(1)&(rp['positions'][ix[p['faces']],1].max(1)<.68)];cf=p['faces'][~np.isin(lab[p['faces']],[11,12]).any(1)];sk=json.loads((ROOT/f'reports/v{version}_model.json').read_text())['m_modelSkeleton'];fe=json.loads((ROOT/f'reports/v{version}_physics.json').read_text())['m_pFeModel']
 for clip,t in [('weapon_stand_idle',0),('weapon_run_n',.2),('weapon_crouch_idle',0)]:
  w,info=(project if version==53 else settle)(g,sk,fe,g.worlds(clip,t));pts=g.pose(p,w);rt=BVHTree.FromPolygons(pts.tolist(),rf.tolist(),all_triangles=True);ct=BVHTree.FromPolygons(pts.tolist(),cf.tolist(),all_triangles=True);hits=crossing_pairs(pts,rf,pts,cf,rt.overlap(ct));row={'version':version,'clip':clip,'time':t,'crossing_ribbon_triangles':len({i for i,j in hits}),'ribbon_triangles':len(rf),'sewn_roots_excluded_above_source_height_m':.68,'offline_approximation':True};rows.append(row);print(row,flush=True)
(ROOT/'reports/v55_ribbon_contacts.json').write_text(json.dumps({'samples':rows,'native_game_executed':False,'source_UV_reference_classification':True},indent=2))
