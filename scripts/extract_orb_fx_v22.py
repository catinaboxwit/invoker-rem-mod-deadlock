import sys,subprocess
from pathlib import Path
sys.path.insert(0,'scripts')
from audit_installed_animation import entries,read_entry
root=Path.cwd();ref=root/'assets/v22_fx_reference';ref.mkdir(exist_ok=True);cli=root/'tools/cli/Source2Viewer-CLI.exe'
for tag,vpk,filters in [('dota',Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk'),['models/heroes/invoker_kid/invoker_kid_quas.vmdl_c','models/heroes/invoker_kid/invoker_kid_wex.vmdl_c','models/heroes/invoker_kid/invoker_kid_exort.vmdl_c','particles/units/heroes/hero_invoker_kid/invoker_kid_']),('deadlock',Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),['particles/abilities/familiar/familiar_ambient_candle.vpcf_c','particles/abilities/familiar/familiar_ambient_ui.vpcf_c'])]:
 idx=entries(vpk)
 for n in idx:
  if not any(n==f or (f.endswith('_') and n.startswith(f) and ('_orb' in n or 'forge_spirit_ambient' in n)) for f in filters):continue
  p=ref/tag/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(read_entry(vpk,idx[n]));o=p.with_suffix('')
  run=subprocess.run([str(cli),'-i',str(p),'-d','-o',str(o)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  assert run.returncode==0,(n,run.stdout[-1000:])
 print(tag,'EXTRACTED')
