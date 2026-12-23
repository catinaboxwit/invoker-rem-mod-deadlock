"""Same animation matrices,44 cape, four different body skinning histories."""
exec((__import__('pathlib').Path(__file__).parent/'investigate_clothes57.py').read_text().split('rows=[]')[0])
rows=[];poseg=gs[56]
for clip in poseg.anim:
 end=max(float(poseg.acc(s['input'])[-1,0]) for s in poseg.anim[clip]['samplers'])
 for t in np.linspace(0,end,5):
  src=poseg.worlds(clip,t);worlds={}
  for ver,g in gs.items():
   w=g.rest.copy()
   for name,i in g.names.items():
    if name in poseg.names:w[i]=src[poseg.names[name]]
   worlds[ver]=w
  cpoints=cg.pose(cape,worlds[44]);ct=BVHTree.FromPolygons(cpoints.tolist(),parts['long'].tolist(),all_triangles=True);row={'clip':clip,'time':float(t)}
  for ver,g in gs.items():
   body=next(p for p in g.primitives if p['material']=='invoker_kid_body');torso=body['faces'][((body['positions'][body['faces'],1]>.30)&(body['positions'][body['faces'],1]<.90)).all(1)&(body['positions'][body['faces'],2].mean(1)<0)];bp=g.pose(body,worlds[ver]);bt=BVHTree.FromPolygons(bp.tolist(),torso.tolist(),all_triangles=True);hits=crossing_pairs(cpoints,parts['long'],bp,torso,ct.overlap(bt));row[str(ver)]=len({i for i,j in hits})
  rows.append(row)
summary={str(v):sum(r[str(v)] for r in rows) for v in gs};differences=sorted(rows,key=lambda r:r['56']-r['44'],reverse=True);print('TOTAL',summary,flush=True);print('WORST DELTAS',differences[:14],flush=True);(ROOT/'reports/v57_directional_history.json').write_text(json.dumps({'same_pose_matrices':True,'native_cloth_simulated':False,'summary':summary,'samples':rows,'worst_deltas':differences[:20]},indent=2))
