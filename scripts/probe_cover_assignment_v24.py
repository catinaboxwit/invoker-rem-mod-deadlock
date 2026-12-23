import sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,'scripts');from v23_native import dm
F=np.array(json.load(open('config/v24_book_opening.json'))['source_to_native_matrix']);p=np.load('reports/v24_book_authored_poses.npz')['positions'][0,:1792];roots=(p-F[:3,3])@np.linalg.inv(F[:3,:3]).T;d=dm.load('assets/v24_reference/dota/models/heroes/invoker_kid/invoker_kid_book_invoker_kid_book_model.dmx');v=next(e for e in d.elements if e.type=='DmeMesh')['currentState'];r=[];l=[]
for i in range(len(roots)):
 weight=sum(w for n,w in zip(v['blendindices$0'][i*2:i*2+2],v['blendweights$0'][i*2:i*2+2]) if n in range(1,6))
 if weight>.9:r.append(roots[i,0])
 if weight<.1:l.append(roots[i,0])
print('r mean',np.mean(r),'l mean',np.mean(l))
