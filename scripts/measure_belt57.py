"""Check actual belt/shirt triangle contact in the compiled animation poses."""
import json,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from surface_match47 import match
from triangle_contacts49 import crossing_pairs
from belt_surface_pose57 import BeltSurface
g=Gltf(ROOT/'assets/compiled_review/v57_garments.gltf');original=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');body=g.primitives[0];ref=original.primitives[0];m=match(ref,body);mask=np.zeros(len(body['positions']),bool);mask[m[np.r_[json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text())[0]['ids'],json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text())[1]['ids']]]]=True;faces=body['faces'][mask[body['faces']].all(axis=1)];leather,buckle=g.primitives[-2:];rows=[]
# Identify the extracted end mesh by its source rest vertices; the gold buckle
# shares the same packed vertex buffer but is not part of this check.
from v23_native import dm
from scipy.spatial import cKDTree
plan=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());d=dm.load(str(Path(plan['content'])/plan['belt_dmx']));endmesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Hanging_Leather_Ends51');ep=np.array(endmesh['currentState']['position$0']);ep=ep[:,[0,2,1]]*np.array([1,1,-1])*.0254;selected=cKDTree(ep).query(buckle['positions'])[0]<2e-5;endpart=buckle.copy();endpart['faces']=buckle['faces'][selected[buckle['faces']].all(axis=1)];assert len(endpart['faces'])==162,len(endpart['faces'])
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','ability_stand_cast','out_of_combat_stand_idle'):
    anim=g.anim[clip];end=max(float(g.acc(s['input'])[-1,0]) for s in anim['samplers'])
    for t in np.linspace(0,end,3):
        world=g.worlds(clip,t);bp=g.pose(body,world);tree=BVHTree.FromPolygons(bp.tolist(),faces.tolist(),all_triangles=True);row={'clip':clip,'time':float(t)}
        for label,p in [('leather',leather),('hanging_ends',endpart)]:
            points=g.pose(p,world);other=BVHTree.FromPolygons(points.tolist(),p['faces'].tolist(),all_triangles=True);pairs=crossing_pairs(bp,faces,points,p['faces'],tree.overlap(other));row[label+'_crossing_triangles']=len({j for i,j in pairs})
        rows.append(row)
summary={label:sum(r[label+'_crossing_triangles'] for r in rows) for label in ('leather','hanging_ends')};(ROOT/'reports/v57_belt_contacts.json').write_text(json.dumps({'samples':rows,'sum_crossing_triangles':summary,'native_game_tested':False,'evaluation':'Compiled skin and animation poses; no cloth solver needed for the belt'},indent=2));print('BELT CONTACT CHECK',summary,flush=True)
