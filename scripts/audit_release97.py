"""Validate cleanup, requested belt swatch, unchanged geometry/cloth and book."""
import copy,json,re,struct,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from outfit91_common import ROOT,loadplan,Gltf
from kv3_resource_writer import blocks
from book_orientation_v44 import metadata_string
from runtime_common import parse_kv3
from inspect_secondary_motion import read,CLI
from audit_installed_animation import entries
p=loadplan(97);base,payload=ROOT/p['base'],ROOT/p['payload'];stage=json.loads((ROOT/'reports/v97_staging.json').read_text());name=p['hero_model']+'_c';a,b=(base/name).read_bytes(),(payload/name).read_bytes();assert all(x==y for x,y in zip(blocks(a)[1],blocks(b)[1]) if x[0]!=b'DATA')
ma,mb=[parse_kv3(metadata_string(dict(blocks(x)[1])[b'DATA'])) for x in (a,b)];oldbook=next(c for c in ma['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27');newbook=next(c for c in mb['BoneConstraintList'] if c.get('m_name')==oldbook['m_name']);check=copy.deepcopy(mb);next(c for c in check['BoneConstraintList'] if c.get('m_name')==oldbook['m_name'])['m_inputList']=oldbook['m_inputList'];assert check==ma
assert stage['book_closed_surface_max_error_m']<1e-7 and stage['book_rigid_target_max_error_m']<.003
ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{i}_garments.gltf') for i in (96,97)]
for x,y in zip(ga.primitives,gb.primitives):
 for key in ('positions','faces','ids','weights','bind','uv','used'):assert np.array_equal(x[key],y[key]),key
for label in ('case_straps22','case_buckles22'):
 rel=f'models/invoker_rem/{label}.vmat_c';before,after=read(base/rel,'DATA'),read(payload/rel,'DATA');expected=copy.deepcopy(before)
 for old,new in zip(expected['m_textureParams'],after['m_textureParams']):
  if old['m_name']=='g_tNormalRoughness':old['m_pValue']=new['m_pValue']
 assert expected==after
normals=[]
for n in stage['added_resources']:
 if '/book_strap_normal_' not in n:continue
 text=subprocess.check_output([str(CLI),'-i',str(payload/n),'-b','DATA'],encoding='utf8');assert re.search(r'Width\s*=\s*1024',text) and re.search(r'Height\s*=\s*1024',text);normals.append({'path':n,'mip_bytes':sum(map(int,re.findall(r'Mip level \d+ - buffer size: (\d+)',text)))})
assert len(normals)==2 and sum(n['mip_bytes'] for n in normals)==2796192
mat=next(m for m in gb.g['materials'] if m['name']=='leather');t=mat['pbrMetallicRoughness']['baseColorTexture']['index'];im=np.asarray(Image.open(gb.path.parent/gb.g['images'][gb.g['textures'][t]['source']]['uri']));core=im[int(.4395*(im.shape[0]-1)),0,:3];top=im[int(.405*(im.shape[0]-1)),0,:3];bottom=im[int(.474*(im.shape[0]-1)),0,:3];assert core.tolist()==[38,6,2],core;assert top.sum()>core.sum()+100 and bottom.sum()>core.sum()+100,(top,bottom)
def refs(blob):
 _,_,_,off,count=struct.unpack_from('<IHHII',blob);out=[]
 for i in range(count):
  at=8+off+12*i;tag,rel,size=struct.unpack_from('<4sII',blob,at)
  if tag!=b'RERL':continue
  b=blob[at+4+rel:at+4+rel+size];offset,num=struct.unpack_from('<II',b)
  for j in range(num):
   at=offset+j*16;_,rel=struct.unpack_from('<QI',b,at);start=at+8+rel;out.append(b[start:b.index(0,start)].decode()+'_c')
 return out
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*_c')};deps={r for n in owned for r in refs((payload/n).read_bytes())};assert not set(stage['removed_resources'])&deps
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'));assert not deps-owned-set(stock)
stage.update(all_geometry_and_skin_byte_exact96=True,physics_byte_exact96=True,book_material_parameters_except_normal_path_exact96=True,safe_private_texture_cleanup=True,belt_exact_requested_color_and_borders=True,belt_main_srgb=core.tolist(),belt_top_border_srgb=top.tolist(),belt_bottom_border_srgb=bottom.tolist(),book_normal_textures=normals,missing_dependencies=[])
(ROOT/'reports/v97_content_audit.json').write_text(json.dumps(stage,indent=2));print('AUDIT97 PASS: exact #260602 + borders; 8MiB normal savings; mesh/physics preserved; closed book preserved',flush=True)
