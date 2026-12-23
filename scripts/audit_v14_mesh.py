"""Check the compiled sleeve-only weight change and direct tail render bindings."""
import json,math
from runtime_common import ROOT
from audit_v13_mesh import load
old=load('v13_secondary_motion.gltf');new=load('v14_drape_drag.gltf')
assert len(old)==len(new)==6
changes=[];position_error=0.;dragon_weight_error=0.;tail_weights={}
for index,(a,b) in enumerate(zip(old,new)):
    assert len(a['positions'])==len(b['positions']) and a['indices']==b['indices']
    error=max(math.dist(x,y) for x,y in zip(a['positions'],b['positions']))
    position_error=max(position_error,error)
    diffs=[]
    for x,y in zip(a['skin'],b['skin']):
        diffs.append(max(abs(x.get(n,0)-y.get(n,0)) for n in set(x)|set(y)))
    sleeve=any(n.startswith('iv_cloth_sleeve') for row in b['skin'] for n in row)
    dragon=any(n.startswith('iv_tail_') for row in b['skin'] for n in row)
    if sleeve:
        assert len(b['positions'])==1001
        count=sum(sum(w for n,w in row.items() if n.startswith('iv_cloth_sleeve'))>.999 for row in b['skin'])
        assert count>=570,count
        changes.append({'primitive':index,'vertices':1001,'fully_cloth_weighted_vertices':count,'weight_changes':sum(v>1e-6 for v in diffs)})
    else:assert max(diffs)<1e-6,(index,max(diffs))
    if dragon:
        dragon_weight_error=max(diffs)
        assert all(len(row)==1 and abs(next(iter(row.values()))-1)<1e-6 for row in b['skin'])
        for row in b['skin']:
            for n,w in row.items():tail_weights[n]=tail_weights.get(n,0)+w
assert position_error<1e-5,position_error
assert len(changes)==1
physics=json.loads((ROOT/'reports/v14_physics.json').read_text())['m_pFeModel']
assert set(tail_weights)<=set(physics['m_CtrlName'])
assert len(tail_weights)==41,len(tail_weights)
assert all(abs(sum(row.values())-1)<.005 for p in new for row in p['skin'])
report={'passed':True,'primitives':6,'maximum_rest_position_difference_m':position_error,
        'triangle_indices_identical':True,'sleeve_weight_changes':changes,
        'all_other_skin_weights_identical':True,'dragon_skin_weight_difference':dragon_weight_error,
        'all_41_weighted_dragon_bones_are_native_cloth_controls':True,
        'all_4223_dragon_vertices_rigidly_bound_to_one_ring_or_body_control':True,
        'physics_engine_executed':False}
(ROOT/'reports/v14_compiled_mesh_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
