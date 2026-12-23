"""Before/after exact triangle crossings; cape settling is an offline approximation."""
import json,sys,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from scipy.spatial import cKDTree
from preview_surface_cloth49 import settle as settle50
from preview_surface_cloth51 import settle as settle51
from triangle_contacts49 import crossing_pairs
ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');oc=next(q for q in ref.primitives if q['material']=='invoker_kid_cape');labels=np.full(len(oc['positions']),-1)
for i,c in enumerate(json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())):labels[c['ids']]=i
rows=[]
if '--after-only' in sys.argv:rows=[r for r in json.loads((ROOT/'reports/v51_layer_contacts.json').read_text())['samples'] if r['version']==50]
for version,solver in ([(51,settle51)] if '--after-only' in sys.argv else [(50,settle50),(51,settle51)]):
 g=Gltf(ROOT/f'assets/compiled_review/v{version}_garments.gltf');p=next(q for q in g.primitives if q['material']=='invoker_kid_cape');lab=labels[cKDTree(np.c_[oc['positions']*.1,oc['uv']*10]).query(np.c_[p['positions']*.1,p['uv']*10])[1]];
 if version in (50,51):
  source_labels=json.loads((ROOT/'config/v51_layers.json').read_text())['surface_component_labels'];jointnames=[g.nodes[j]['name'] for j in p['joints']]
  for i in range(len(lab)):
   bone=jointnames[int(p['ids'][i,np.argmax(p['weights'][i])])]
   if bone in source_labels:lab[i]=source_labels[bone]
 parts={n:p['faces'][np.isin(lab[p['faces']],ids).all(axis=1)] for n,ids in [('outer',[3,4]),('mantle',[2]),('centerL',[11]),('centerR',[12])]};sk=json.loads((ROOT/f'reports/v{version}_model.json').read_text())['m_modelSkeleton'];fe=json.loads((ROOT/f'reports/v{version}_physics.json').read_text())['m_pFeModel']
 for clip,t in [('weapon_stand_idle',0),('weapon_run_n',.3),('weapon_crouch_idle',0),('ability_stand_cast',.3)]:
  w,info=solver(g,sk,fe,g.worlds(clip,t));points=g.pose(p,w);trees={n:BVHTree.FromPolygons(points.tolist(),faces.tolist(),all_triangles=True) for n,faces in parts.items()};row={'version':version,'clip':clip,'time':t,'offline_solver':info}
  for a,b in [('outer','mantle'),('outer','centerL'),('outer','centerR'),('centerL','mantle'),('centerR','mantle'),('centerL','centerR')]:
   pairs=crossing_pairs(points,parts[a],points,parts[b],trees[a].overlap(trees[b]));row[a+'_'+b]=len({j for i,j in pairs})
  rows.append(row);print('LAYER',version,clip,{k:v for k,v in row.items() if isinstance(v,int)},flush=True)
summary={str(v):{k:sum(r[k] for r in rows if r['version']==v) for k in ('outer_mantle','outer_centerL','outer_centerR')} for v in (50,51)}
(ROOT/'reports/v51_layer_contacts.json').write_text(json.dumps({'samples':rows,'summary':summary,'remaining_intersections_present':True,'interpretation':'Offline intersections are reduced overall, not eliminated; includes attached and hidden regions. Crouch remains a concern. This is not native engine validation.','native_solver_executed':False,'offline_PBD_approximation':True},indent=2))
