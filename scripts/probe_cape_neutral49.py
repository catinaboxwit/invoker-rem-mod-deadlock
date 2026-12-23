"""Choose cape root goal direction against actual posed torso triangles."""
import sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from scipy.spatial.transform import Rotation as R
from cloth_pose46 import Gltf
from surface_match47 import match
g=Gltf(ROOT/'assets/compiled_review/v49_garments.gltf');ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');body=next(p for p in g.primitives if p['material']=='invoker_kid_body');cape=next(p for p in g.primitives if p['material']=='invoker_kid_cape');bm=match(next(p for p in ref.primitives if p['material']==body['material']),body);cm=match(next(p for p in ref.primitives if p['material']==cape['material']),cape);bg=json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text());cg=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());bodymask=np.zeros(len(body['positions']),bool);bodymask[bm[np.r_[bg[0]['ids'],bg[1]['ids']]]]=1;bodyfaces=body['faces'][bodymask[body['faces']].all(axis=1)];outer=np.zeros(len(cape['positions']),bool);outer[cm[np.r_[cg[3]['ids'],cg[4]['ids']]]]=1;outer&=cape['positions'][:,1]<.73;faces=cape['faces'][outer[cape['faces']].all(axis=1)];idle=g.worlds('weapon_stand_idle',0);root=g.names['root_motion'];columns=(0,1,3,4);banks=[];weight=.85
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','ability_stand_cast','out_of_combat_stand_idle'):
    anim=g.anim[clip];end=max(float(g.acc(s['input'])[-1,0]) for s in anim['samplers'])
    for t in np.linspace(0,end,3):
        w=g.worlds(clip,t);bp=g.pose(body,w);banks.append((clip,float(t),w,BVHTree.FromPolygons(bp.tolist(),bodyfaces.tolist(),all_triangles=True)))
results=[]
for angle in (-2,):
    offsets={c:R.from_matrix(idle[root,:3,:3]).inv()*R.from_rotvec(np.array([1.,0,0])*np.deg2rad(angle))*R.from_matrix(idle[g.names[f'iv_cloth_cape_{c}_0'],:3,:3]) for c in columns};samples=[]
    for clip,t,w,tree in banks:
        w=w.copy()
        if angle==-2:
            heading=w[root]@np.linalg.inv(idle[root]);vertical=w[g.names['spine_3'],:3,3]-heading[:3,:3]@idle[g.names['spine_3'],:3,3]-heading[:3,3]
            for c in columns:
                for l in range(4):
                    i=g.names[f'iv_cloth_cape_{c}_{l}'];w[i]=heading@g.rest[i];w[i,:3,3]+=vertical
        elif angle==-1:
            for c in columns:
                for l in range(4):
                    i=g.names[f'iv_cloth_cape_{c}_{l}'];w[i]=w[g.names['spine_3']]@np.linalg.inv(g.rest[g.names['spine_3']])@g.rest[i]
        elif angle:
            for c in columns:
                i=g.names[f'iv_cloth_cape_{c}_0'];current=R.from_matrix(w[i,:3,:3]);target=R.from_matrix(w[root,:3,:3])*offsets[c];q=R.from_rotvec((target*current.inv()).as_rotvec()*weight)*current;m=w[i].copy();m[:3,:3]=q.as_matrix();delta=m@np.linalg.inv(w[i])
                for level in range(4):
                    j=g.names[f'iv_cloth_cape_{c}_{level}'];w[j]=delta@w[j]
        cp=g.pose(cape,w);other=BVHTree.FromPolygons(cp.tolist(),faces.tolist(),all_triangles=True);hitfaces=sorted(set(j for i,j in tree.overlap(other)));n=len(hitfaces);distal=sum(float(cape['positions'][faces[j],1].mean())<.60 for j in hitfaces);samples.append({'clip':clip,'time':t,'crossings':n,'distal_crossings':distal})
    row={'angle':angle,'weight':weight,'total_crossings':sum(x['crossings'] for x in samples),'distal_crossings':sum(x['distal_crossings'] for x in samples),'samples':samples};results.append(row);print('ANGLE',angle,'CROSSINGS',row['total_crossings'],'DISTAL',row['distal_crossings'],flush=True)
(ROOT/'reports/v49_cape_goal_probe.json').write_text(json.dumps(results,indent=2))
