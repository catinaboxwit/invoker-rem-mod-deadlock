import sys
from pathlib import Path
sys.path.insert(0,'scripts');from v23_native import dm,channels,sample,R
c=channels(dm.load(str(Path('assets/v24_reference/dota/models/heroes/invoker_kid/invoker_kid_book_idle_rare_2_book.dmx'))))
a=R.from_quat(sample(c[('root','orientation')],1.9))
for t in [1.9,2.2,2.5]:
 b=R.from_quat(sample(c[('root','orientation')],t));print(t,(a.inv()*b).as_euler('xyz',degrees=True),sample(c[('root','position')],t))
