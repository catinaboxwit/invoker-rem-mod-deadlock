import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from inspect_secondary_motion import read
s=read(Path('assets/rem/patch_20261105/familiar.vnmskel_c'),'DATA');idx=s['m_boneIDs'].index('tail_8')
for p in Path('staging/v22_compiled/models/invoker_rem').rglob('*.vnmclip_c'):
 d=read(p,'DATA')
 if d['m_skeleton']!='models/heroes_wip/familiar/familiar.vnmskel':continue
 print(p,d['m_bIsAdditive'],d['m_trackCompressionSettings'][idx])
