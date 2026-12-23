"""Extract a read-only particle reference closure from the two installed games."""
import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
paths={'deadlock':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),
       'dota':Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk')}
roots={'deadlock':['particles/weapon_fx/familiar/familiar_tracer.vpcf_c','particles/weapon_fx/familiar/familiar_muzzle_flash.vpcf_c','particles/weapon_fx/familiar/familiar_tracer_impact.vpcf_c','particles/abilities/familiar/familiar_gun_stream.vpcf_c','scripts/heroes.vdata_c','scripts/abilities.vdata_c'],
       'dota':['particles/units/heroes/hero_invoker_kid/invoker_kid_base_attack_quas.vpcf_c']}
out={}
for tag,vpk in paths.items():
 index=entries(vpk);queue=list(roots[tag]);seen={}
 while queue:
  n=queue.pop(0)
  if n in seen:continue
  assert n in index,n
  file=ROOT/'assets/v17_reference'/tag/n;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(read_entry(vpk,index[n]))
  raw=subprocess.check_output([str(CLI),'-i',str(file)],encoding='utf8')
  refs=[r+'_c' for r in re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)]
  seen[n]=refs
  if n.endswith(('.vpcf_c','.vmat_c')):queue.extend(r for r in refs if r in index and r.endswith(('.vpcf_c','.vmat_c','.vtex_c')))
  if n.endswith(('.vpcf_c','.vmat_c','.vdata_c')):
   args=[str(CLI),'-i',str(file)]
   if n.endswith('.vdata_c'):
    dump=ROOT/f'reports/v17_{Path(n).name.split(".")[0]}_dump.txt'
    with dump.open('w') as f:subprocess.run(args+['-b','DATA'],stdout=f,check=True)
    if n=='scripts/abilities.vdata_c':
     text=dump.read_text();start=text.index('\n\tability_familiar_primary_weapon_bubblegun =');end=text.index('\n\tability_',start+2)
     (ROOT/'reports/v17_primary_weapon_reference.txt').write_text(text[start:end])
   else:subprocess.run(args+['-d','-o',str(file).removesuffix('_c')],stdout=subprocess.DEVNULL,check=True)
 out[tag]=seen;print(tag,len(seen),'references extracted',flush=True)
(ROOT/'reports/v17_particle_survey.json').write_text(json.dumps(out,indent=2))
