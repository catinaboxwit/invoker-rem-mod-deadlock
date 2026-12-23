"""Compile and stage the fit while retaining all accepted book metadata."""
import copy,json,re,shutil,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v47_plan.json').read_text());sdk=ROOT.parent/'tools/Reduced_CSDK_13';log=ROOT/'reports/v47_compile_hero.log'
with log.open('w') as f:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(Path(p['content'])/p['hero_model']),'-game',str(sdk/'game/citadel'),'-nop4','-fshallow'],stdout=f,stderr=subprocess.STDOUT)
t=log.read_text(errors='replace');assert r.returncode==0 and '0 failed' in t and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',t,re.I),str(log)
name=p['hero_model']+'_c';base=ROOT/p['base'];game=Path(p['game']);old=(base/name).read_bytes();new=(game/name).read_bytes();a=metadata_string(dict(blocks(old)[1])[b'DATA']);b=metadata_string(dict(blocks(new)[1])[b'DATA']);ma=parse_kv3(a);mb=parse_kv3(b);tail=mb['BoneConstraintList'][-2:];assert len(mb['BoneConstraintList'])==len(ma['BoneConstraintList'])+2 and all(x['_class']=='COrientConstraint' for x in tail);start=a.index('[',a.index('BoneConstraintList'));end=start+1;depth=1
while depth:depth+=(a[end]=='[')-(a[end]==']');end+=1
prefix=a[:end-1];text=prefix+('' if prefix.rstrip().endswith(',') else ',')+'\n'+',\n'.join(serialize(x) for x in tail)+',\n'+a[end-1:];expected=copy.deepcopy(ma);expected['BoneConstraintList'].extend(tail);assert parse_kv3(text)==expected;compileddata=dict(blocks(new)[1])[b'DATA'];patched=replace_data(new,replace_metadata_string(compileddata,text));(game/name).write_bytes(patched);payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);shutil.copy2(game/name,payload/name);model=read(payload/name,'DATA');physics=read(payload/name,'PHYS');(ROOT/'reports/v47_model.json').write_text(json.dumps(model,indent=2));(ROOT/'reports/v47_physics.json').write_text(json.dumps(physics,indent=2));pack(payload,ROOT/'reports/v47_review.vpk');review=ROOT/'staging/v47_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v46_review_game/gameinfo.gi').read_text().replace('v46_compiled','v47_compiled'));print('COMPILED / STAGED; original metadata retained plus two right-cuff orientations')
