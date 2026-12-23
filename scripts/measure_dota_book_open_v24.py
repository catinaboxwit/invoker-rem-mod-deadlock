import sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,'scripts');from v23_native import dm,hierarchy,channels,sample,R,transform,worlds
p=Path('assets/v24_reference/dota/models/heroes/invoker_kid/invoker_kid_book_idle_rare_2_book.dmx');d=dm.load(str(p));c=channels(d);clip=next(e for e in d.elements if e.type=='DmeChannelsClip');print('time',dict(clip['timeFrame']),'fps',clip.get('frameRate'));print('keys',list(c)[:5])
for t in np.arange(0,3.6,.1):
 print(round(t,2),[(n,np.round(R.from_quat(sample(c[(n,'orientation')],t)).as_euler('xyz',degrees=True),1).tolist()) for n in ['page_l','page_r']])
