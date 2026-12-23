import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from inspect_secondary_motion import read;from v23_native import dm,channels,hierarchy
s=read(Path('assets/rem/patch_20261105/familiar.vnmskel_c'),'DATA');print('lowLOD49',list(enumerate(s['m_boneIDs'][:49])))
for name in ['weapon_stand_idle','weapon_stand_idle_long','weapon_to_occ_idle','out_of_combat_stand_idle']:
 p=Path('assets/v24_reference/deadlock/models/heroes_wip/familiar/clips')/(name+'.vnmclip_c');d=read(p,'DATA');print(name,d['m_nNumFrames'],d['m_flDuration'],d['m_bIsAdditive']);print('guide tracks',[(n,d['m_trackCompressionSettings'][s['m_boneIDs'].index(n)]['m_bIsRotationStatic'],d['m_trackCompressionSettings'][s['m_boneIDs'].index(n)]['m_constantRotation']) for n in ['balloon_a_1','pillow_w_tassel_0','tail_finger_1']])
