import sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,'scripts');from v23_native import dm,hierarchy,worlds,channels,sample,transform,R
from inspect_secondary_motion import read
root=Path('assets/v24_reference/deadlock/models/heroes_wip/familiar/clips')
for name in ['weapon_stand_idle','weapon_stand_idle_long','weapon_to_occ_idle','out_of_combat_stand_idle']:
 d=dm.load(str(root/(name+'.dmx')));j,p=hierarchy(next(e for e in d.elements if e.type=='DmeModel'));c=channels(d);dur=float(next(e for e in d.elements if e.type=='DmeChannelsClip')['timeFrame']['duration']);res=[]
 for t in [0,dur*.25,dur*.5,dur*.75,dur]:
  loc={n:transform(v['transform']) for n,v in j.items()}
  for (n,a),ch in c.items():
   if a=='position':loc[n][:3,3]=sample(ch,t)
   elif a=='orientation':loc[n][:3,:3]=R.from_quat(sample(ch,t)).as_matrix()
  w=worlds(j,p,loc);res.append([round(t,2),np.round(w['hand_L'][:3,3],1).tolist(),np.round(w['pillow_1'][:3,3],1).tolist()])
 print(name,res)
