"""Verify the sole head-target edit, original mesh buffers and material colors."""
import copy,json
import numpy as np
from PIL import Image
from outfit91_common import *
from book_orientation_v44 import metadata_string
from kv3_resource_writer import blocks
from runtime_common import parse_kv3
p=loadplan(96);a=json.loads((ROOT/'reports/build96/authoring.json').read_text());s=json.loads((ROOT/'reports/v96_staging.json').read_text());name=p['hero_model']+'_c';old=(ROOT/p['base']/name).read_bytes();new=(ROOT/p['payload']/name).read_bytes();mb={}
for tag in (old,new):mb[id(tag)]=parse_kv3(metadata_string(dict(blocks(tag)[1])[b'DATA']))
expected=copy.deepcopy(mb[id(old)]);i=a['constraint_index'];expected['BoneConstraintList'][i]['m_targets'][0]['m_vOffset']=a['head_target_after_source'];assert expected==mb[id(new)];assert np.max(abs(np.array(a['head_target_after_source'])-a['head_target_before_source']-[-.005/.0254,0,0]))<1e-9
before=np.linalg.norm(a['head_target_before_source'])*.0254;after=np.linalg.norm(a['head_target_after_source'])*.0254;assert .0049<before-after<.0051
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf') for v in (95,96)]
for x,y in zip(ga.primitives,gb.primitives):
 for key in ('positions','faces','uv','ids','weights','bind','used'):assert np.array_equal(x[key],y[key]),key
def image_for(material):
 m=next(m for m in gb.g['materials'] if m['name']==material);t=m['pbrMetallicRoughness']['baseColorTexture']['index'];return np.asarray(Image.open(gb.path.parent/gb.g['images'][gb.g['textures'][t]['source']]['uri']))
for mat,col in (('leather',s['belt_brown_srgb']),('gold',s['gold_srgb'])):
 im=image_for(mat);assert np.ptp(im.reshape(-1,im.shape[-1]),axis=0).max()==0;assert im.reshape(-1,im.shape[-1])[0,:3].tolist()==col
s.update(compiled_mesh_and_skin_exact95=True,neck_length_before_m=before,neck_length_after_m=after,neck_length_reduction_m=before-after,geometry_or_physics_simulation_added=False)
(ROOT/'reports/v96_content_audit.json').write_text(json.dumps(s,indent=2));print('AUDIT96 PASS; target neck length',before,'->',after,'m; mesh/skin exact95; verified belt and gold colors')
