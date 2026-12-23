import sys,subprocess
from pathlib import Path
sys.path.insert(0,'scripts');from audit_installed_animation import entries,read_entry
v=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk');i=entries(v);n='particles/abilities/familiar/familiar_weapon_orb_flame.vpcf_c';p=Path('assets/v22_fx_reference/deadlock')/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(read_entry(v,i[n]));r=subprocess.run(['tools/cli/Source2Viewer-CLI.exe','-i',str(p),'-d','-o',str(p).removesuffix('_c')],capture_output=True);print('extracted',r.returncode)
