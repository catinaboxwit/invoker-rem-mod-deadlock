"""Read original Dota sleeve physics and compare visible weights with the port."""
import json
from collections import Counter
from runtime_common import ROOT
from inspect_secondary_motion import read
from audit_v13_mesh import load

result={}
for name in ('persona','sleeves'):
    path=ROOT/f'assets/invoker_persona/physics_reference/{name}.vmdl_c'
    data=read(path,'DATA')
    try:phys=read(path,'PHYS')
    except (IndexError,ValueError):phys={}
    (ROOT/f'reports/dota_{name}_model.json').write_text(json.dumps(data,indent=2))
    (ROOT/f'reports/dota_{name}_physics.json').write_text(json.dumps(phys,indent=2))
    fe=phys.get('m_pFeModel') or {}
    names=fe.get('m_CtrlName',[])
    selected=[(i,n) for i,n in enumerate(names) if any(s in n.lower() for s in ('sleeve','cuff','arm','elbow'))]
    result[name]={'model_bones':data['m_modelSkeleton']['m_boneName'],
                  'physics_nodes':fe.get('m_nNodeCount',0),
                  'control_names':names,'sleeve_controls':[
        {'name':n,'node':i,'static':i<fe['m_nStaticNodes'],'integrator':fe['m_NodeIntegrator'][i],
         'inverse_mass':fe['m_NodeInvMasses'][i]} for i,n in selected]}
old=load('v13_secondary_motion.gltf')
rows=[]
for p in old:
    weights=Counter();cloth=[]
    for row in p.get('skin',[]):
        for n,w in row.items():weights[n]+=w
        cloth.append(sum(w for n,w in row.items() if n.startswith('iv_cloth_sleeve')))
    if max(cloth,default=0)>.01:
        rows.append({'vertices':len(p['positions']),'weighted_sleeve_vertices':sum(w>.01 for w in cloth),
                     'major_sleeve_cloth_vertices':sum(w>.75 for w in cloth),'fully_dynamic_vertices':sum(w>.99 for w in cloth),
                     'mean_sleeve_cloth_weight_among_weighted':sum(cloth)/sum(w>.01 for w in cloth),
                     'top_weights':weights.most_common(18)})
result['port_sleeve_weights']=rows
(ROOT/'reports/persona_sleeve_comparison.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
