exec(open('scripts/measure_belt50.py').read().split('for clip in ')[0])
w0=g.worlds('weapon_stand_idle',0);bp0=g.pose(body,w0)
for clip,t in [('weapon_run_s',.3),('ability_stand_cast',0),('weapon_crouch_idle',0)]:
 world=g.worlds(clip,t);bp=g.pose(body,world);tree=BVHTree.FromPolygons(bp.tolist(),faces.tolist(),all_triangles=True)
 for label,p in [('leather',leather),('buckle',buckle)]:
  points=g.pose(p,world);other=BVHTree.FromPolygons(points.tolist(),p['faces'].tolist(),all_triangles=True);pairs=crossing_pairs(bp,faces,points,p['faces'],tree.overlap(other));ids=np.unique(faces[list({i for i,j in pairs})]) if pairs else []
  if len(ids):print(clip,label,'ref bounds',bp0[ids].min(axis=0),bp0[ids].max(axis=0),'uv',body['uv'][ids].min(axis=0),body['uv'][ids].max(axis=0),flush=True)
