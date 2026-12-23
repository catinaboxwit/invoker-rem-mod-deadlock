"""Change only two attachment offsets, retaining every other resource block."""
import copy,json,shutil,struct,hashlib
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from kv3_resource_writer import blocks
from patch_kv5_numbers53 import patch
from inspect_secondary_motion import read
from package_dmm import pack
old=json.loads((ROOT/'config/runtime_v53_plan.json').read_text());p=copy.deepcopy(old);p.update(version='0.1.0-runtime-test.54-palm-centered-orbs',base='staging/v53_compiled',payload='staging/v54_compiled',content=str(ROOT.parent/'tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_palm54'),game=str(ROOT.parent/'tools/Reduced_CSDK_13/game/citadel_addons/invoker_rem_palm54'));base=ROOT/p['base'];payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);source=Path(old['content']);content=Path(p['content']);content.mkdir(exist_ok=True,parents=True);text=(source/p['hero_model']).read_text();doc=parse_kv3(text)
for n in walk(doc):
 for val in n.values():
  if isinstance(val,str) and len(val)<240 and (source/val).is_file():
   out=content/val;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/val,out)
offset=json.loads((ROOT/'config/v54_hand_fit.json').read_text())['offset_source']
for n in walk(doc):
 if n.get('_class')=='Attachment' and n.get('name') in ('iv_orb_cluster22','muzzle_fx'):n['relative_origin']=offset
raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';import re
raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(content/p['hero_model']).write_text(raw)
name=p['hero_model']+'_c';blob=(base/name).read_bytes();version,rows=blocks(blob);mi=next(i for i,(tag,b) in enumerate(rows) if tag==b'MDAT');before=read(base/name,'MDAT');targets={};expected=copy.deepcopy(before)
for i,row in enumerate(before['m_attachments']):
 if row['key'] in ('iv_orb_cluster22','muzzle_fx'):
  for k,x in enumerate(offset):targets[('m_attachments',i,'value','m_vInfluenceOffsets',0,k)]=x
  expected['m_attachments'][i]['value']['m_vInfluenceOffsets'][0]=offset
assert len(targets)==6;rows[mi]=(b'MDAT',patch(rows[mi][1],targets));out=bytearray(struct.pack('<IHHII',0,12,version,8,len(rows))+bytes(12*len(rows)))
for i,(tag,data) in enumerate(rows):
 while len(out)%8:out.append(0)
 pos=16+12*i;struct.pack_into('<4sII',out,pos,tag,len(out)-(pos+4),len(data));out.extend(data)
struct.pack_into('<I',out,0,len(out));(payload/name).write_bytes(out);after=read(payload/name,'MDAT')
for i,row in enumerate(after['m_attachments']):
 if row['key'] in ('iv_orb_cluster22','muzzle_fx'):assert max(abs(x-y) for x,y in zip(row['value']['m_vInfluenceOffsets'][0],offset))<1e-6;expected['m_attachments'][i]=row
assert after==expected
oldrows=blocks(blob)[1];newrows=blocks(bytes(out))[1];assert all(a==b for i,(a,b) in enumerate(zip(oldrows,newrows)) if i!=mi)
p['compile_sources']=[];(ROOT/'config/runtime_v54_plan.json').write_text(json.dumps(p,indent=2));owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};changed=[n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()];assert changed==[name];report={'passed':True,'changed_resources':changed,'payload_hashes':{name:hashlib.sha256(out).hexdigest()},'only_six_attachment_numeric_leaves_changed':True,'all_other_blocks_exact53':True,'full_reading_state_center_unchanged':True,'fit':json.loads((ROOT/'config/v54_hand_fit.json').read_text()),'native_game_tested':False};(ROOT/'reports/v54_content_audit.json').write_text(json.dumps(report,indent=2));pack(payload,ROOT/'reports/v54_review.vpk');print('BUILT54: only orb and matching muzzle attachment offsets changed')
