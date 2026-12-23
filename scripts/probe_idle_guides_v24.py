import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from v23_native import dm,hierarchy,channels
m=dm.load(str(Path('assets/rem/v9_clip_templates/weapon_run_n.dmx')));j,p=hierarchy(next(e for e in m.elements if e.type=='DmeModel'));print('tail parent',[(n,p.get(n)) for n in j if 'tail_finger' in n]);c=channels(m);print('tail',[list(v) for v in c[('tail_finger_0','orientation')]['log']['layers'][0]['values']][:3])
