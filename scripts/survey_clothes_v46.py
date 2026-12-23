import json,sys
from pathlib import Path
import numpy as np
from cloth_pose46 import Gltf,edge_stats
ROOT=Path(__file__).resolve().parents[1];g=Gltf(ROOT/'assets/compiled_review/v42_open_book.gltf');records=[]
for clip in g.anim:
    a=g.anim[clip];end=max(float(g.acc(s['input'])[-1,0]) for s in a['samplers']);print('SURVEY',clip,flush=True)
    for time in np.linspace(0,end,9):
        world=g.worlds(clip,time)
        for p in g.primitives:
            if p['material'] not in ('invoker_kid_body','invoker_kid_cape','invoker_kid_sleeves'):continue
            v=g.pose(p,world);stats=edge_stats(p,v);names=np.array([g.nodes[n].get('name','') for n in p['joints']]);weight=p['weights'];ids=p['ids'];regions={}
            for region,parts in [('waist',('pelvis','spine_0','spine_1')),('shoulders',('clavicle_L','clavicle_R','arm_upper_L','arm_upper_R')),('trousers',('leg_upper_L','leg_upper_R','leg_lower_L','leg_lower_R'))]:
                mask=np.sum(weight*np.isin(names[ids],parts),axis=1)>.5;regions[region]=edge_stats(p,v,mask)
            records.append({'clip':clip,'time':float(time),'material':p['material'],'stats':stats,'regions':regions})
worst={}
for mat in sorted({r['material'] for r in records}):
    rows=sorted([r for r in records if r['material']==mat],key=lambda x:x['stats']['p99'],reverse=True);worst[mat]=rows[:6]
report={'no_native_physics_or_procedural_constraints_executed':True,'pose_samples':len(g.anim)*9,'records':records,'worst_by_material':worst};(ROOT/'reports/v46_pose_strain_survey.json').write_text(json.dumps(report,indent=2));print(json.dumps(worst,indent=2))
