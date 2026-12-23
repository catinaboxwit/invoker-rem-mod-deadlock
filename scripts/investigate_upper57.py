"""Same animation matrices,44 cape, four different body skinning histories."""
exec((__import__('pathlib').Path(__file__).parent/'investigate_clothes57.py').read_text().split('rows=[]')[0])
all_cape_faces=cape['faces'][np.isin(labels[cape['faces']],[0,1,2,3,4]).all(1)]
rows=[];poseg=gs[56];gs[57]=Gltf(ROOT/'assets/compiled_review/v57_garments.gltf')
b44=next(p for p in gs[44].primitives if p['material']=='invoker_kid_body')
def signature(p,f):return tuple(sorted(tuple(np.round(p['uv'][i],6)) for i in f))
mask44=((b44['positions'][b44['faces'],1]>.60)&(b44['positions'][b44['faces'],1]<.90)).all(1)&(b44['positions'][b44['faces'],2].mean(1)<0)
keys={signature(b44,f) for f in b44['faces'][mask44]}
torso_by_version={}
for v,g in gs.items():
 body=next(p for p in g.primitives if p['material']=='invoker_kid_body');torso_by_version[v]=body['faces'][[signature(body,f) in keys for f in body['faces']]]
print('MATCHED_TORSO_FACES',{v:len(f) for v,f in torso_by_version.items()},flush=True)
for clip in poseg.anim:
 end=max(float(poseg.acc(s['input'])[-1,0]) for s in poseg.anim[clip]['samplers'])
 for t in np.linspace(0,end,5):
  src=poseg.worlds(clip,t);worlds={}
  for ver,g in gs.items():
   w=g.rest.copy()
   for name,i in g.names.items():
    if name in poseg.names:w[i]=src[poseg.names[name]]
   worlds[ver]=w
  cpoints=cg.pose(cape,worlds[44]);ct=BVHTree.FromPolygons(cpoints.tolist(),all_cape_faces.tolist(),all_triangles=True);row={'clip':clip,'time':float(t)}
  for ver,g in gs.items():
   body=next(p for p in g.primitives if p['material']=='invoker_kid_body');torso=torso_by_version[ver];bp=g.pose(body,worlds[ver]);bt=BVHTree.FromPolygons(bp.tolist(),torso.tolist(),all_triangles=True);hits=crossing_pairs(cpoints,all_cape_faces,bp,torso,ct.overlap(bt));row[str(ver)]=len({i for i,j in hits})
  rows.append(row)
summary={str(v):sum(r[str(v)] for r in rows) for v in gs};differences=sorted(rows,key=lambda r:r['56']-r['44'],reverse=True);print('TOTAL',summary,flush=True);print('WORST DELTAS',differences[:14],flush=True);(ROOT/'reports/v57_upper_history.json').write_text(json.dumps({'same_pose_matrices':True,'native_cloth_simulated':False,'summary':summary,'samples':rows,'worst_deltas':differences[:20]},indent=2))
