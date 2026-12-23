import sys,numpy as np
from pathlib import Path
sys.path.insert(0,'scripts');from v23_native import dm,hierarchy,worlds,transform,channels,sample,R
p=Path('assets/v24_reference/dota/models/heroes/invoker_kid');d=dm.load(str(p/'invoker_kid_book_invoker_kid_book_model.dmx'));m=next(e for e in d.elements if e.type=='DmeModel');mesh=next(e for e in d.elements if e.type=='DmeMesh');v=mesh['currentState'];print('joints',[(i,j.name) for i,j in enumerate(m['jointList'])]);print('fields',[(k,len(v[k])) for k in v.keys() if '$0' in k]);print('mesh material',[f['material']['mtlName'] for f in mesh['faceSets']]);j,par=hierarchy(m);bw=worlds(j,par);a=dm.load(str(p/'invoker_kid_book_idle_rare_2_book.dmx'));c=channels(a);verts=np.array([list(p) for p in v['position$0']]);print('bindbnds',verts.min(0),verts.max(0))
for t in [1.9,2.2,2.5]:
 loc={n:transform(b['transform']) for n,b in j.items()}
 for (n,k),ch in c.items():
  if k=='position':loc[n][:3,3]=sample(ch,t)
  elif k=='orientation':loc[n][:3,:3]=R.from_quat(sample(ch,t)).as_matrix()
 w=worlds(j,par,loc);pos=[]
 for i,p in enumerate(verts):
  pt=np.r_[p,1];r=np.zeros(4)
  for n,weight in zip(v['blendindices$0'][i*v['jointCount']:(i+1)*v['jointCount']],v['blendweights$0'][i*v['jointCount']:(i+1)*v['jointCount']]):
   if weight:r+=weight*(np.linalg.inv(w['root'])@w[m['jointList'][n].name]@np.linalg.inv(bw[m['jointList'][n].name])@pt)
  pos.append(r[:3])
 pp=np.array(pos);print(t,pp.min(0),pp.max(0),'size',np.ptp(pp,axis=0))

