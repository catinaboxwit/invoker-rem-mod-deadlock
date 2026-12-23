"""Separate purple core faces for self illumination; retain original gold finish."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from PIL import Image
from runtime_common import ROOT,parse_kv3,serialize
from v23_native import dm
p=json.loads((ROOT/'config/runtime_v39_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v35_plan.json').read_text());content=Path(p['content']);source=Path(old['content']);doc=dm.load(str(source/'models/invoker_rem/octarine35/octarine_core.dmx'));doc.allow_random_ids=True;mesh=next(e for e in doc.elements if e.type=='DmeMesh');v=mesh['currentState'];texpath=source/'materials/models/invoker_rem/octarine35/hermit_crab_octarine_color_png_a0d48f2d.png';image=np.array(Image.open(texpath).convert('RGB'))/255.;h,w=image.shape[:2];original=mesh['faceSets'][0];gold=[];purple=[];poly=[];classified=[]
def sample(uv):
 x=int(np.clip(uv[0]*(w-1),0,w-1));y=int(np.clip(uv[1]*(h-1),0,h-1));return image[y,x]
for i in original['faces']:
 if i<0:
  uv=np.array([list(v['texcoord$0'][v['texcoord$0Indices'][j]]) for j in poly]);samples=[sample(t) for t in [uv.mean(0),*uv]];votes=sum(b>g*1.08 and b>r*.65 for r,g,b in samples);is_purple=votes>=3;(purple if is_purple else gold).extend(poly+[-1]);classified.append(is_purple);poly=[]
 else:poly.append(int(i))
assert len(purple)>500 and len(gold)>500,(len(purple),len(gold));original['faces']=dm.make_array(gold,int);second=doc.add_element('purple_core','DmeFaceSet');second['faces']=dm.make_array(purple,int);material=doc.add_element('octarine_core_purple','DmeMaterial');material['mtlName']=p['purple_core_material'];second['material']=material;mesh['faceSets']=dm.make_array([original,second],dm.Element);outpath='models/invoker_rem/pages39/octarine_core.dmx';out=content/outpath;out.parent.mkdir(parents=True,exist_ok=True);doc.write(str(out),'binary',9)
f=source/p['container_model'];modeldoc=parse_kv3(f.read_text())
for n in next(n for n in modeldoc['rootNode']['children'] if n['_class']=='RenderMeshList')['children']:n['filename']=outpath
out=content/p['container_model'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(f.read_text().splitlines()[0]+'\n'+serialize(modeldoc)+'\n')
base=(source/p['container_material']).read_text();rgb=np.array(p['purple_rgb'])/255.;linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4);extras='\n "F_SELF_ILLUM" "1"\n "TextureSelfIllumMask1" "[1 1 1 0]"\n "g_flSelfIllumScale1" "0.65"\n "g_flSelfIllumAlbedoFactor1" "0.0"\n "g_vSelfIllumTint1" "['+' '.join(map(str,linear.tolist()))+' 0]"\n';matpath=content/p['purple_core_material'];matpath.parent.mkdir(parents=True,exist_ok=True);matpath.write_text(base.rsplit('}',1)[0]+extras+'}\n')
for rel in re.findall(r'"(materials/[^"\n]+\.png)"',base):
 target=content/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/rel,target)
report={'purple_triangles':len(purple)//4,'gold_triangles':len(gold)//4,'total_triangles':len(classified),'original_positions_normals_uvs_skin_unchanged':True,'texture_bytes_unchanged':True,'emissive_only_on_purple_faces':True,'purple_srgb':p['purple_rgb'],'purple_linear_tint':linear.tolist(),'self_illumination_scale':.65,'gold_original_material':p['container_material'],'core_material':p['purple_core_material']};(ROOT/'config/v39_core_material.json').write_text(json.dumps(report,indent=2));print('CORE MATERIALS',report['purple_triangles'],'purple;',report['gold_triangles'],'gold triangles')
