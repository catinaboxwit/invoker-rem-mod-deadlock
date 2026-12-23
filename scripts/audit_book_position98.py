import copy,json
import numpy as np
from outfit91_common import ROOT,loadplan,Gltf
from runtime_common import parse_kv3
from book_orientation_v44 import metadata_string
from kv3_resource_writer import blocks
p=loadplan(98);s=json.loads((ROOT/'reports/v98_staging.json').read_text());name=p['hero_model']+'_c';old,new=(ROOT/p['base']/name).read_bytes(),(ROOT/p['payload']/name).read_bytes();assert all(a==b for a,b in zip(blocks(old)[1],blocks(new)[1]) if a[0]!=b'DATA')
ma,mb,m96=[parse_kv3(metadata_string(dict(blocks(x)[1])[b'DATA'])) for x in (old,new,(ROOT/'staging/v96_compiled'/name).read_bytes())];index=next(i for i,c in enumerate(ma['BoneConstraintList']) if c.get('m_name')=='persona_book_skeletal_open27');check=copy.deepcopy(mb);check['BoneConstraintList'][index]=ma['BoneConstraintList'][index];assert check==ma;original=next(c for c in m96['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27');actual=mb['BoneConstraintList'][index]
for a,b in zip(original['m_inputList'],actual['m_inputList']):
 assert a['m_inputValue']==b['m_inputValue'];assert np.array_equal(np.array(a['m_outputTransformList'])[:,3:],np.array(b['m_outputTransformList'])[:,3:])
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (97,98)]
for a,b in zip(ga.primitives,gb.primitives):
 for key in ('positions','faces','uv','ids','weights','bind','used'):assert np.array_equal(a[key],b[key]),key
assert s['book_closed_max_error_m']<1e-7 and s['book_translation_target_max_error_m']<.001;s.update(compiled_geometry_and_skin_verified=True,book_orientation_restored_without_new_rotation=True)
(ROOT/'reports/v98_content_audit.json').write_text(json.dumps(s,indent=2));print('AUDIT98 PASS: original96 rotations and scale exact; geometry/skin/PHYS exact97; reading translations only')
