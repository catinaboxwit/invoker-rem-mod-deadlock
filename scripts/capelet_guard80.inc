# Fit underside protection to the actual rear capelet triangles, replacing flat roof.
mesh=meshes['PersonaCape60_CollarBowTie'];state=mesh['currentState'];pos=np.array(state['position$0'])*.0254;pi=np.array(state['position$0Indices']);faces=pi[np.array([i for fs in mesh['faceSets'] for i in fs['faces'] if i>=0]).reshape(-1,3)];structure=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_shoulder']['components'];ids=[i for c in structure if c['component'] in (0,1) for i in c['ids']];faces=faces[np.isin(faces,ids).all(1)];tri=pos[faces];tri=tri[(tri.mean(1)[:,0]<-.04)&(tri.mean(1)[:,2]>.78)&(tri.mean(1)[:,2]<1.02)];vertical=tri[:,:,[2,0,1]]
for x in np.arange(-.32,-.039,.035):
 last=None
 for y in np.arange(-.32,.321,.025):
  hits=intersections(vertical,np.arange(len(tri)*3).reshape(-1,3),np.array([x,y]))
  if not hits:last=None;continue
  point=np.array([x,y,min(z for z,c in hits)-.012])
  if last is not None and np.linalg.norm(point-last)<.05:
   edge=point-last;radius=.004;mask=176;safe=True
   for n,node,node_radius,node_mask in nodes:
    if not node_mask&mask:continue
    t=np.clip((node-last)@edge/(edge@edge),0,1)
    if np.linalg.norm(node-last-t*edge)<node_radius+radius+.005:safe=False;break
   if safe:
    ends=[(inv@np.r_[v/.0254,1])[:3].tolist() for v in (last,point)];name=f'capelet80_underside_{len(guards):03d}';shape={'_class':'ClothShapeCapsule','name':name,'parent_bone':'spine_3','point0':ends[0],'point1':ends[1],'radius0':radius/.0254,'radius1':radius/.0254,'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.0};cloth['children'].append(shape);guards.append({'name':name,'inner':'capelet','outer':'rear_layers','mask':mask,'native_endpoints_m':[last.tolist(),point.tolist()],'radius_m':radius,'source_shape':shape})
  last=point

