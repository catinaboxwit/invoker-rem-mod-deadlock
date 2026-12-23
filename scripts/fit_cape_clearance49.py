"""Fit the outer surface against sampled torso triangles in animation-goal poses."""
import json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from surface_match47 import match
from cape_goal49 import apply_goals
from triangle_contacts49 import crossing_pairs
g=Gltf(ROOT/'assets/compiled_review/v49_garments.gltf');ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');previous=Gltf(ROOT/'assets/compiled_review/v48_garments.gltf');body=next(p for p in g.primitives if p['material']=='invoker_kid_body');cape=next(p for p in g.primitives if p['material']=='invoker_kid_cape');bm=match(next(p for p in ref.primitives if p['material']==body['material']),body);cm=match(next(p for p in ref.primitives if p['material']==cape['material']),cape);bg=json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text());cg=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());mask=np.zeros(len(body['positions']),bool);mask[bm[np.r_[bg[0]['ids'],bg[1]['ids']]]]=1;bodyfaces=body['faces'][mask[body['faces']].all(axis=1)];outer=np.zeros(len(cape['positions']),bool);outer[cm[np.r_[cg[3]['ids'],cg[4]['ids']]]]=1;outerids=np.flatnonzero(outer);faces=cape['faces'][outer[cape['faces']].all(axis=1)];movable=outer&(cape['positions'][:,1]<.76);free=np.clip((.76-cape['positions'][:,1])/.12,0,1);free*=movable;sk=json.loads((ROOT/'reports/v49_model.json').read_text())['m_modelSkeleton'];frames=json.loads((ROOT/'config/v49_surface_fit.json').read_text())['cape_goals'];banks=[];root=g.names['root_motion'];delta=np.zeros_like(cape['positions'],dtype=float)
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','ability_stand_cast','out_of_combat_stand_idle'):
    anim=g.anim[clip];end=max(float(g.acc(s['input'])[-1,0]) for s in anim['samplers'])
    for t in np.linspace(0,end,3):
        world=apply_goals(g,sk,g.worlds(clip,t),frames);bp=g.pose(body,world);base=g.pose(cape,world);mats=(world[cape['joints']]@cape['bind'])[:,:3,:3];jac=sum(cape['weights'][:,k,None,None]*mats[cape['ids'][:,k]] for k in range(4));back=(world[root]@np.linalg.inv(g.worlds('weapon_stand_idle',0)[root]))[:3,:3]@np.array([0.,0.,-1.]);back/=np.linalg.norm(back);banks.append((clip,float(t),base,jac,back,BVHTree.FromPolygons(bp.tolist(),bodyfaces.tolist(),all_triangles=True),bp))
# Weld geometrically identical compiler duplicates for fitting so UV seams do
# not split. Preserve actual front/back thickness where coordinates differ.
groups={}
for i in outerids:groups.setdefault(tuple(np.round(cape['positions'][i],6)),[]).append(int(i))
edges=cape['edges'][outer[cape['edges']].all(axis=1)];neighbors={int(i):set() for i in outerids}
for a,b in edges:neighbors[int(a)].add(int(b));neighbors[int(b)].add(int(a))
history=[]
for iteration in range(16):
    total=0;distal=0
    for clip,t,base,jac,back,tree,bp in banks:
        posed=base+np.einsum('nij,nj->ni',jac,delta);other=BVHTree.FromPolygons(posed.tolist(),faces.tolist(),all_triangles=True);pairs=crossing_pairs(bp,bodyfaces,posed,faces,tree.overlap(other));hitfaces=sorted(set(j for i,j in pairs));total+=len(hitfaces);distal+=sum(cape['positions'][faces[j],1].mean()<.60 for j in hitfaces);updates={}
        for j in hitfaces:
            ids=faces[j];point=posed[ids].mean(axis=0);outside=Vector((point+back*.9).tolist());hit,normal,index,distance=tree.ray_cast(outside,Vector((-back).tolist()),1.8)
            if hit is None:continue
            depth=float(np.dot(np.array(hit)-point,back))+.012
            if depth<=0:continue
            matrix=np.average(jac[ids],axis=0,weights=np.maximum(free[ids],.001));change=np.linalg.pinv(matrix)@back*min(depth,.025)
            for i in ids:
                if free[i]<=0:continue
                value=change*free[i]
                if i not in updates or np.linalg.norm(value)>np.linalg.norm(updates[i]):updates[int(i)]=value
        for i,value in updates.items():delta[i]+=value*.85
        for ids in groups.values():delta[ids]=np.mean(delta[ids],axis=0)
        lengths=np.linalg.norm(delta,axis=1);delta*=np.minimum(1.,.24/np.maximum(lengths,1e-8))[:,None]
    # Gentle edge regularization, with a fixed shoulder attachment.
    old=delta.copy()
    for i,nears in neighbors.items():
        if nears:delta[i]=old[i]*.92+np.mean(old[list(nears)],axis=0)*.08
    delta*=free[:,None];history.append({'iteration':iteration,'crossing_triangles_during_sweep':int(total),'distal_during_sweep':int(distal),'max_added_shift_m':float(np.linalg.norm(delta,axis=1).max())});print(history[-1],flush=True)
    if total<10:break
mapping=match(next(p for p in previous.primitives if p['material']==cape['material']),cape);inverse={int(j):i for i,j in enumerate(mapping)};baseids=[inverse[int(i)] for i in outerids];np.savez(ROOT/'config/v49_cape_clearance.npz',ids=np.array(baseids),delta=delta[outerids]);(ROOT/'reports/v49_cape_clearance_fit.json').write_text(json.dumps({'iterations':history,'fitted_pose_count':len(banks),'native_physics_executed':False,'max_added_shift_m':float(np.linalg.norm(delta,axis=1).max())},indent=2));print('SAVED clearance fit',flush=True)
