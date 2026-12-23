"""FK triangle contact comparisons. No native cloth simulation."""
import json,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));site=Path('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
if site.exists():sys.path.append(str(site))
from cloth_pose46 import Gltf
from surface_match47 import match
from garment_surface49 import waist_masks
from cape_goal49 import apply_goals
from preview_surface_cloth49 import settle
from triangle_contacts49 import crossing_pairs

ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');rows=[]
for version in (48,49):
    g=Gltf(ROOT/f'assets/compiled_review/v{version}_garments.gltf');body=next(p for p in g.primitives if p['material']=='invoker_kid_body');cape=next(p for p in g.primitives if p['material']=='invoker_kid_cape');groups={}
    for mat,p in [('body',body),('cape',cape)]:
        old=next(q for q in ref.primitives if q['material']==p['material']);m=match(old,p);groups[mat]=[m[c['ids']] for c in json.loads((ROOT/f'reports/v47_components_invoker_kid_{mat}.json').read_text())]
    # Use Build48 labels mapped to49, rather than reselecting vertices by their
    # newly sculpted height and biasing the comparison.
    labelg=Gltf(ROOT/'assets/compiled_review/v48_garments.gltf');labelbody=next(p for p in labelg.primitives if p['material']==body['material']);mp=match(next(p for p in ref.primitives if p['material']==body['material']),labelbody);labels=waist_masks(labelbody,mp[json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text())[0]['ids']]);to_new=match(labelbody,body);brown,blue,shirt=[np.zeros(len(body['positions']),bool) for i in range(3)]
    for target,label in zip((brown,blue,shirt),labels):target[to_new[np.flatnonzero(label)]]=1
    wrap=brown|blue;shirtfaces=body['faces'][shirt[body['faces']].all(axis=1)];bandfaces=body['faces'][wrap[body['faces']].all(axis=1)];bodymask=np.zeros(len(body['positions']),bool);bodymask[np.r_[groups['body'][0],groups['body'][1]]]=1;bodyfaces=body['faces'][bodymask[body['faces']].all(axis=1)]
    outer=np.zeros(len(cape['positions']),bool);outer[np.r_[groups['cape'][3],groups['cape'][4]]]=1;outer&=cape['positions'][:,1]<.73;outerfaces=cape['faces'][outer[cape['faces']].all(axis=1)]
    for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','ability_stand_cast','out_of_combat_stand_idle'):
        anim=g.anim[clip];end=max(float(g.acc(s['input'])[-1,0]) for s in anim['samplers'])
        for t in np.linspace(0,end,3):
            world=g.worlds(clip,t)
            if version==49 and '--raw' not in sys.argv:world,siminfo=settle(g,json.loads((ROOT/'reports/v49_model.json').read_text())['m_modelSkeleton'],json.loads((ROOT/'reports/v49_physics.json').read_text())['m_pFeModel'],world)
            bp=g.pose(body,world);cp=g.pose(cape,world);torso=BVHTree.FromPolygons(bp.tolist(),bodyfaces.tolist(),all_triangles=True,epsilon=0.);outerbvh=BVHTree.FromPolygons(cp.tolist(),outerfaces.tolist(),all_triangles=True,epsilon=0.);pairs=crossing_pairs(bp,bodyfaces,cp,outerfaces,torso.overlap(outerbvh));capecount=len(set(j for i,j in pairs));shirtbvh=BVHTree.FromPolygons(bp.tolist(),shirtfaces.tolist(),all_triangles=True,epsilon=0.);bandbvh=BVHTree.FromPolygons(bp.tolist(),bandfaces.tolist(),all_triangles=True,epsilon=0.);bandpairs=crossing_pairs(bp,shirtfaces,bp,bandfaces,shirtbvh.overlap(bandbvh))
            # Shared boundary triangles intentionally touch. Omit those; measure
            # independent surface crossings and ray depths at triangle centers.
            bandpairs=[(i,j) for i,j in bandpairs if not set(shirtfaces[i])&set(bandfaces[j])];bandcount=len(set(j for i,j in bandpairs));originxz=np.mean(bp[np.unique(shirtfaces)][:,[0,2]],axis=0);depths=[]
            for point in bp[bandfaces].mean(axis=1):
                origin=Vector((float(originxz[0]),float(point[1]),float(originxz[1])));delta=Vector(point.tolist())-origin;radius=delta.length
                if radius<.03:continue
                direction=delta.normalized();outside=origin+direction*.8;hit,normal,index,distance=shirtbvh.ray_cast(outside,-direction,.8)
                if hit is not None:depths.append(.8-distance-radius)
            rows.append({'version':version,'clip':clip,'time':float(t),'outer_cape_crossing_triangles':capecount,'distal_cape_crossing_triangles':int(sum(cape['positions'][outerfaces[j],1].mean()<.60 for i,j in set(pairs))),'waist_crossing_triangles':bandcount,'waist_ray_samples_behind_shirt':sum(d>.002 for d in depths),'waist_max_penetration_m':max([0.]+depths)})
    print('MEASURED',version,flush=True)
summary={str(v):{'cape_crossings':sum(r['outer_cape_crossing_triangles'] for r in rows if r['version']==v),'waist_crossings':sum(r['waist_crossing_triangles'] for r in rows if r['version']==v),'waist_behind_samples':sum(r['waist_ray_samples_behind_shirt'] for r in rows if r['version']==v),'max_waist_penetration_m':max(r['waist_max_penetration_m'] for r in rows if r['version']==v)} for v in (48,49)}
(ROOT/'reports/v49_contacts.json').write_text(json.dumps({'summary':summary,'samples':rows,'native_physics_executed':False,'after_cape_uses_offline_PBD_approximation':True,'BVH_candidates_filtered_by_triangle_narrow_phase':True},indent=2));print(summary,flush=True)
