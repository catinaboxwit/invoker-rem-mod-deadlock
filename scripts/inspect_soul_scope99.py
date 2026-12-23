"""Read current game resource ownership and hero/container selection fields."""
import json
from pathlib import Path
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
from inspect_secondary_motion import read
out=ROOT/'reports/build99';out.mkdir(exist_ok=True);archive=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk');index=entries(archive)
def walk(d,path=()):
 if isinstance(d,dict):
  for k,v in d.items():
   if any(s in k.lower() for s in ('soul','container','holding_gold','money')):yield path+(k,),v
   yield from walk(v,path+(k,))
 elif isinstance(d,list):
  for i,v in enumerate(d):yield from walk(v,path+(i,))
for name in ('scripts/generic_data.vdata_c','scripts/heroes.vdata_c'):
 file=out/Path(name).name;file.write_bytes(read_entry(archive,index[name]));d=read(file,'DATA');(out/(file.stem+'.json')).write_text(json.dumps(d,indent=2));hits=[]
 for path,value in walk(d):
  if isinstance(value,(str,int,float,bool)):hits.append({'path':path,'value':value})
  elif isinstance(value,dict):hits.append({'path':path,'keys':list(value)})
 (out/(file.stem+'_soul_fields.json')).write_text(json.dumps(hits,indent=2));print(name,json.dumps(hits,indent=2)[:14000])
