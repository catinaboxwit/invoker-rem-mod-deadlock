from pathlib import Path
root=Path(__file__).resolve().parents[1];t=(root/'scripts/probe_book_positions98.py').read_text();t=t.replace("native_pose('hand_R').translation","native_pose('hand_L').translation")
start=t.index('best=[]');end=t.index("out=ROOT/'reports/build98'",start)
t=t[:start]+'''best=[]
# Zero rotation first; only compare a tiny2-degree alternative if it avoids
# a much larger displacement. Scale remains exactly one in every candidate.
for angle in (0,-2):
 for forward_mm in (0,20,40,60,80,100,120):
  for up_mm in (-40,-20,0,20,40,60,80):
   for side_mm in (-60,-40,-20,0,20,40,60,80):
    world=Vector((side_mm/1000,-forward_mm/1000,up_mm/1000));local=np.array(basis@world);localaxis=np.array(basis@Vector((1,0,0)));hits=[]
    for s in states[:4]:
     axis=s['rotation']@localaxis;rot=np.array(Matrix.Rotation(math.radians(angle),3,Vector(axis)));pp=s['pivot']+(s['points']-s['pivot'])@rot.T+s['rotation']@local;count=len(BVHTree.FromPolygons(pp,bookfaces,all_triangles=True).overlap(s['cape']));hits.append(count)
    cost=float(np.linalg.norm(local))+.015*abs(angle);best.append({'scale':1.,'tilt_degrees':angle,'tilt_axis_local':localaxis.tolist(),'forward_mm':forward_mm,'up_mm':up_mm,'side_mm':side_mm,'local_offset_m':local.tolist(),'max_intersections':max(hits),'sum_intersections':sum(hits),'hits':hits,'cost':cost})
 print('POSITION98 angle',angle,'best',sorted(best,key=lambda r:(r['max_intersections'],r['cost']))[:2],flush=True)
# Add pure slides within the book plane to preserve its contact depth.
points=states[0]['points'];indices=sorted({i for f in bookfaces for i in f});q=points[indices];values,axes=np.linalg.eigh(np.cov(q.T));plane=axes[:,-2:];plane_normal=axes[:,0]
for a in range(-140,141,10):
 for b in range(-140,141,10):
  world=plane@np.array([a/1000,b/1000]);local=np.array(basis@Vector(world));hits=[]
  for s in states[:4]:
   pp=s['points']+s['rotation']@local;hits.append(len(BVHTree.FromPolygons(pp,bookfaces,all_triangles=True).overlap(s['cape'])))
  best.append({'scale':1.,'tilt_degrees':0,'plane_slide':True,'local_offset_m':local.tolist(),'world_offset_m':world.tolist(),'max_intersections':max(hits),'sum_intersections':sum(hits),'hits':hits,'cost':float(np.linalg.norm(local))})
best.sort(key=lambda r:(r['max_intersections'],r['cost']));best=best[:40]
for r in best[:20]:
 r['all_pose_hits']=[]
 for s in states:
  axis=s['rotation']@np.array(r.get('tilt_axis_local',[1,0,0]));rot=np.array(Matrix.Rotation(math.radians(r['tilt_degrees']),3,Vector(axis)));pp=s['pivot']+(s['points']-s['pivot'])@rot.T+s['rotation']@np.array(r['local_offset_m']);r['all_pose_hits'].append(len(BVHTree.FromPolygons(pp,bookfaces,all_triangles=True).overlap(s['cape'])))
print('FINAL POSITION98 BEST',best[:4],flush=True)
'''+t[end:];t=t.replace('position_probe.json','position_final_probe.json');(root/'scripts/probe_book_positions_final98.py').write_text(t)
