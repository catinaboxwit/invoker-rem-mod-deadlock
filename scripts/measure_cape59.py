"""Compare long-panel source width, strain and actual triangle intersections."""
import sys,json,numpy as np,collections
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from triangle_contacts49 import crossing_pairs
ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');rp=next(q for q in ref.primitives if q['material']=='invoker_kid_cape');cs=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());mask=np.zeros(len(rp['positions']),bool);mask[np.r_[cs[3]['ids'],cs[4]['ids']]]=True;rf=rp['faces'][mask[rp['faces']].all(1)]
def signature(p,f):return tuple(sorted(tuple(np.round(p['uv'][i],6)) for i in f))
keys={signature(rp,f) for f in rf};gs={v:Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (57,58,59)};rows=[];summary={};details={}
for v,g in gs.items():
 cape=next(q for q in g.primitives if q['material']=='invoker_kid_cape');body=next(q for q in g.primitives if q['material']=='invoker_kid_body');long=cape['faces'][[signature(cape,f) in keys for f in cape['faces']]];torso=body['faces'][((body['positions'][body['faces'],1]>.30)&(body['positions'][body['faces'],1]<.92)).all(1)&(body['positions'][body['faces'],2].mean(1)<0)];edges=np.unique(np.sort(np.r_[long[:,[0,1]],long[:,[1,2]],long[:,[0,2]]],axis=1),axis=0);rest_lengths=np.linalg.norm(cape['positions'][edges[:,0]]-cape['positions'][edges[:,1]],axis=1);valid=rest_lengths>.002;edges=edges[valid];rest_lengths=rest_lengths[valid];worst_ratio=0.;min_ratio=1.;ratios=[]
 for clip in g.anim:
  end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
  for t in np.linspace(0,end,5):
   w=g.worlds(clip,t);cp=g.pose(cape,w);bp=g.pose(body,w);ct=BVHTree.FromPolygons(cp.tolist(),long.tolist(),all_triangles=True);bt=BVHTree.FromPolygons(bp.tolist(),torso.tolist(),all_triangles=True);hits=crossing_pairs(cp,long,bp,torso,ct.overlap(bt));ratio=np.linalg.norm(cp[edges[:,0]]-cp[edges[:,1]],axis=1)/rest_lengths;worst_ratio=max(worst_ratio,float(ratio.max()));min_ratio=min(min_ratio,float(ratio.min()));ratios.extend(ratio.tolist());rows.append({'version':v,'clip':clip,'time':float(t),'crossing_cape_triangles':len({i for i,j in hits}),'upper':len({i for i,j in hits if cape['positions'][long[i],1].mean()>=.74}),'waist':len({i for i,j in hits if .40<=cape['positions'][long[i],1].mean()<.74}),'hem':len({i for i,j in hits if cape['positions'][long[i],1].mean()<.40})})
 summary[str(v)]=sum(r['crossing_cape_triangles'] for r in rows if r['version']==v);details[str(v)]={'long_triangles':len(long),'edge_ratio_min':min_ratio,'edge_ratio_max':worst_ratio,'edge_ratio_p01_p50_p99':np.quantile(ratios,[.01,.5,.99]).tolist()};print('CONTACT59',v,summary[str(v)],details[str(v)],flush=True)
report={'native_cloth_simulated':False,'same_uv_defined_long_panels':True,'summary':summary,'strain':details,'region_summary':{str(v):{k:sum(r[k] for r in rows if r['version']==v) for k in ('upper','waist','hem')} for v in gs},'samples':rows};(ROOT/'reports/v59_contacts.json').write_text(json.dumps(report,indent=2))
