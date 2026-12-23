"""Decompile the current full-body clip sources, including installed custom spin."""
import json,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
from inspect_secondary_motion import read,CLI
vpk=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk');idx=entries(vpk);base=ROOT/'staging/v31_compiled';names=[n for n in idx if n.startswith('models/heroes_wip/familiar/clips/') and n.endswith('.vnmclip_c') and '+' not in Path(n).name];names+=['models/invoker_rem/v10/double_jump.vnmclip_c']
def extract(name):
 source=base/name
 if not source.exists():
  source=ROOT/'assets/v32_reference/native'/name;source.parent.mkdir(parents=True,exist_ok=True);source.write_bytes(read_entry(vpk,idx[name]))
 data=read(source,'DATA')
 if data['m_bIsAdditive']:return {'override':name.removesuffix('_c'),'additive':True}
 out=ROOT/'assets/v32_reference/pose_sources'/name.removesuffix('_c');out.parent.mkdir(parents=True,exist_ok=True);r=subprocess.run([str(CLI),'-i',str(source),'--game',str(ROOT/'staging/v31_review_game/gameinfo.gi'),'-d','-o',str(out)],capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;assert out.with_suffix('.dmx').exists();return {'name':out.stem,'override':name.removesuffix('_c'),'additive':False,'source_dmx':str(out.with_suffix('.dmx')),'source_clip':str(out),'original_compiled':str(source)}
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(extract,names))
(ROOT/'config/v32_pose_source_inventory.json').write_text(json.dumps(rows,indent=2));print('SURVEYED',len(rows),'clips;',sum(not r['additive'] for r in rows),'full poses;',sum(r['additive'] for r in rows),'additive clips retained')
