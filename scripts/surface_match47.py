"""Match unchanged UV vertices across compiler vertex/triangle reordering."""
import collections
import numpy as np
from scipy.optimize import linear_sum_assignment

def match(old,new):
    a=collections.defaultdict(list);b=collections.defaultdict(list)
    for i,uv in enumerate(old['uv']):a[tuple(uv)].append(i)
    for i,uv in enumerate(new['uv']):b[tuple(uv)].append(i)
    assert a.keys()==b.keys();mapping=np.zeros(len(old['positions']),int)
    for key,ids in a.items():
        js=b[key];assert len(ids)==len(js)
        cost=np.linalg.norm(old['positions'][ids,None]-new['positions'][None,js],axis=2);rows,cols=linear_sum_assignment(cost)
        for row,col in zip(rows,cols):mapping[ids[row]]=js[col]
    def faces(p):
        result=[]
        for tri in p['faces']:
            uv=[tuple(p['uv'][i]) for i in tri];result.append(min(tuple(uv),tuple(uv[1:]+uv[:1]),tuple(uv[2:]+uv[:2])))
        return collections.Counter(result)
    assert faces(old)==faces(new)
    return mapping
