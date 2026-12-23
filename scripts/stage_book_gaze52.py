"""Preserve Build51 cloth and all metadata except the book translations."""
import copy,json,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers48 import replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v52_plan.json').read_text());base=ROOT/p['base'];game=Path(p['game']);name=p['hero_model']+'_c';a=(base/name).read_bytes();b=(game/name).read_bytes();ab=dict(blocks(a)[1]);bb=dict(blocks(b)[1]);oldtext=metadata_string(ab[b'DATA']);meta=parse_kv3(oldtext);driver=json.loads((ROOT/'config/v52_book_gaze.json').read_text())['book_driver'];idx=next(i for i,c in enumerate(meta['BoneConstraintList']) if c.get('m_name')==driver['m_name']);meta['BoneConstraintList'][idx]=driver;newtext=oldtext.splitlines()[0]+'\n'+serialize(meta)+'\n';b=replace_data(b,replace_metadata_string(bb[b'DATA'],newtext));b=replace_block(b,b'PHYS',ab[b'PHYS']);(game/name).write_bytes(b)
a_data=read(base/name,'DATA');b_data=read(game/name,'DATA')
for k in a_data['m_modelSkeleton']:
 if k not in ('m_nFlag','m_boneSphere'):assert a_data['m_modelSkeleton'][k]==b_data['m_modelSkeleton'][k],k
assert dict(blocks(b)[1])[b'PHYS']==ab[b'PHYS'];assert parse_kv3(metadata_string(dict(blocks(b)[1])[b'DATA']))==meta
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);changed=[]
for f in game.rglob('*'):
 if not f.is_file():continue
 rel=f.relative_to(game)
 if not (base/rel).exists() or f.read_bytes()!=(base/rel).read_bytes():
  assert (base/rel).exists(),rel;changed.append(rel.as_posix());(payload/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,payload/rel)
expected={n+'_c' for n in p['compile_sources']};extra=set(changed)-expected;assert all(n.endswith('_vmorf.vtex_c') for n in extra),extra;assert expected<=set(changed)
(ROOT/'reports/v52_model.json').write_text(json.dumps(b_data,indent=2));(ROOT/'reports/v52_physics.json').write_text(json.dumps(read(payload/name,'PHYS'),indent=2));(ROOT/'reports/v52_staging.json').write_text(json.dumps({'passed':True,'changed_resources':changed,'physics_bytes_exact51':True,'all_original_metadata_except_book_translations_exact51':True,'skeleton_order_parents_binds_exact51':True},indent=2));pack(payload,ROOT/'reports/v52_review.vpk');review=ROOT/'staging/v52_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v51_review_game/gameinfo.gi').read_text().replace('v51_compiled','v52_compiled'));print('STAGED52',changed)
