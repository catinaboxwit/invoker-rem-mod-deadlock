"""Retain accepted procedural book/neck metadata around the new clothing skin."""
import copy,json,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v48_plan.json').read_text());name=p['hero_model']+'_c';base=ROOT/p['base'];game=Path(p['game']);a=(base/name).read_bytes();b=(game/name).read_bytes();aa=blocks(a)[1];bb=blocks(b)[1];assert len(aa)==len(bb) and [t for t,d in aa]==[t for t,d in bb];olddata=dict(aa)[b'DATA'];newdata=dict(bb)[b'DATA'];patched=replace_data(b,replace_metadata_string(newdata,metadata_string(olddata)));(game/name).write_bytes(patched)
old=read(base/name,'DATA');new=read(game/name,'DATA');before=copy.deepcopy(old);after=copy.deepcopy(new);before['m_modelSkeleton'].pop('m_boneSphere');after['m_modelSkeleton'].pop('m_boneSphere');before['m_modelSkeleton'].pop('m_nFlag');after['m_modelSkeleton'].pop('m_nFlag');assert before==after
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);shutil.copy2(game/name,payload/name);pack(payload,ROOT/'reports/v48_review.vpk');review=ROOT/'staging/v48_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v42_review_game/gameinfo.gi').read_text().replace('v42_compiled','v48_compiled'));(ROOT/'reports/v48_model.json').write_text(json.dumps(new,indent=2));print('STAGED only hero model; exact accepted book/neck/cloth metadata; physics updated')
