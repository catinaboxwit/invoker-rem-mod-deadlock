"""Read-only comparison of the accepted belt and original buckle shape."""
import json
import numpy as np
from outfit91_common import *

ctx=Context();p=loadplan(93);d=dm.load(str(Path(p['content'])/p['belt_dmx']))
original=dm.load(str(next((ROOT/'reports/build60/original/dota_shoulder').glob('*.dmx'))));og=data(original,next(e for e in original.elements if e.type=='DmeMesh'))
gold=data(d,mesh(d,'Gold_Buckle50'));ends=data(d,mesh(d,'Hanging_Leather_Ends51'));band=data(d,mesh(d,'Leather_Belt50'))
gp=pose(gold['positions'],gold['rows'],ctx.ref);ep=pose(ends['positions'],ends['rows'],ctx.ref)
ids=map_original(gold,og);op=og['positions'][ids]*SCALE
for name,q in [('gold93',gp),('original',op),('ends93',ep),('band93',pose(band['positions'],band['rows'],ctx.ref))]:print(name,'points',len(q),'range',q.min(0).tolist(),q.max(0).tolist(),'extent',np.ptp(q,axis=0).tolist())
print('gold rows',collections.Counter(tuple(sorted(r.items())) for r in gold['rows']))
print('original to current yz spread',np.ptp(gp[:,1:]-op[:,1:],axis=0))
print('gold vertices',np.round(np.c_[np.arange(len(gp)),gp,op[:,0]-op[:,0].min()],5).tolist())
print('ends faces',len(ends['faces']),'band',len(band['faces']),'gold',len(gold['faces']))
N=len(ep)//2;print('end paired thickness',np.quantile(np.linalg.norm(ep[:N]-ep[N:],axis=1),[0,.5,1]).tolist());print('pair deltas range', (ep[:N]-ep[N:]).min(0).tolist(),(ep[:N]-ep[N:]).max(0).tolist())
