"""Audit the unused low-LOD tail guide against every installed Familiar clip."""
import sys,json,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
from v23_native import dm,channels,sample,R
VPK=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk');idx=entries(VPK);names=[n for n in idx if n.startswith('models/heroes_wip/familiar/clips/') and n.endswith('.vnmclip_c')];CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe';REF=ROOT/'assets/v24_reference/all_clips';REF.mkdir(exist_ok=True)
def one(n):
 p=REF/Path(n).name
 if not p.exists():p.write_bytes(read_entry(VPK,idx[n]))
 out=p.with_name(p.name.removesuffix('_c'))
 if not out.with_suffix('.dmx').exists():
  r=subprocess.run([str(CLI),'-i',str(p),'--game',str(ROOT/'staging/v22_review_game/gameinfo.gi'),'-d','-o',str(out)],capture_output=True);assert r.returncode==0
 d=dm.load(str(out.with_suffix('.dmx')));c=channels(d);q=c[('tail_8','orientation')];pos=c[('tail_8','position')];times=[float(t) for t in q['log']['layers'][0]['times']];angles=[]
 # Additive deltas do not independently define the local bone frame.
 if '+non_additive' not in n and any(k in n for k in ('aim_','shoot_idle','landing_impact_idle','dodge_lean','run_lean')):return {'clip':n,'additive_candidate':True}
 for t in times:
  z=R.from_quat(sample(q,t)).apply([0,0,1]);direction=-sample(pos,t);direction/=np.linalg.norm(direction);angles.append(float(np.degrees(np.arccos(np.clip(np.dot(z,direction),-1,1)))))
 return {'clip':n,'minimum_angle':min(angles),'maximum_angle':max(angles)}
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(one,names))
maximum=max(r.get('maximum_angle',0) for r in rows);report={'clip_count':len(rows),'guide':'tail_8 -> tail_7','maximum_stock_angle_degrees':maximum,'clips':rows};(ROOT/'reports/v24_guide_survey.json').write_text(json.dumps(report,indent=2));print('SURVEYED',len(rows),'clips; maximum local guide angle',maximum)
