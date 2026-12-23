"""Prepare isolated compile/stage/export and focused render tools for94."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for old,new in [('compile_garments93.py','compile_buckle94.py'),('export_garments93.py','export_buckle94.py')]:
    text=(ROOT/'scripts'/old).read_text().replace('93','94')
    (ROOT/'scripts'/new).write_text(text)
text=(ROOT/'scripts/stage_garments93.py').read_text().replace('93','94').replace('92','93')
(ROOT/'scripts/stage_buckle94.py').write_text(text)
text=(ROOT/'scripts/review_garments93.py').read_text().replace('93','94')
start=text.index('for clip,frame,label,offset in [');end=text.index(']:\n for light',start)
views=[('weapon_stand_idle',0,'belt_front',(0,-4.2,.1)),('weapon_stand_idle',0,'belt_side',(-3.8,-1.5,.2)),('weapon_stand_idle',0,'belt_right',(3.8,-1.5,.2)),('weapon_stand_idle',0,'belt_top',(-1,-4.2,1.5)),('weapon_run_n',5,'belt_running',(0,-4.2,.1)),('weapon_run_s',5,'belt_backward',(0,-4.2,.1)),('weapon_crouch_idle',0,'belt_crouch',(0,-4.2,.1)),('melee_quick_1',7,'belt_melee',(0,-4.2,.1)),('weapon_stand_idle',0,'belt_cool',(0,-4.2,.1))]
text=text[:start]+'for clip,frame,label,offset in '+repr(views)+text[end+1:]
(ROOT/'scripts/review_buckle94.py').write_text(text)
print('Prepared94 compile/stage/export/render tools')
