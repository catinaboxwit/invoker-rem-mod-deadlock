"""Reuse the real Dota courier's Octarine component on the native soul container."""
import json,shutil,re
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize
from v23_native import dm
old=json.loads((ROOT/'config/runtime_v34_plan.json').read_text());p=dict(old,version='0.1.0-runtime-test.35-octarine-container',base='staging/v34_compiled',clips=[],seeds=[]);p['vessel_status']='Replaced by Octarine courier-shell mesh; shared soul-container resource'
for k in ('content','game'):
 p[k]=old[k].replace('invoker_rem_vessel34','invoker_rem_octarine35')
 if not Path(p[k]).exists():shutil.copytree(old[k],p[k])
content=Path(p['content']);game=Path(p['game'])
for source in (ROOT/p['base']).rglob('*_c'):
 out=game/source.relative_to(ROOT/p['base']);out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,out)
donor=dm.load(str(ROOT/'assets/v35_reference/dota/models/items/courier/hermit_crab/hermit_crab_octarine_hermit_crab.dmx'));mesh=next(e for e in donor.elements if e.type=='DmeMesh');src=mesh['currentState'];faces=next(f for f in mesh['faceSets'] if f['material']['mtlName'].endswith('/hermit_crab_octarine.vmat'));corners=sorted({i for i in faces['faces'] if i>=0});mapping={c:i for i,c in enumerate(corners)}
original=ROOT/'assets/v34_reference/deadlock/models/props_gameplay/soul_container/soul_container_soul_container.dmx';doc=dm.load(str(original));dstmesh=next(e for e in doc.elements if e.type=='DmeMesh');dst=dstmesh['currentState'];original_positions=np.array([list(v) for v in dst['position$0']]);points=np.array([list(src['position$0'][src['position$0Indices'][c]]) for c in corners]);lo,hi=points.min(0),points.max(0);target_lo,target_hi=original_positions.min(0),original_positions.max(0);factor=float(max(target_hi-target_lo)/max(hi-lo));center=(lo+hi)/2;target_center=(target_lo+target_hi)/2;fit=(points-center)*factor+target_center;n=len(corners)
dst['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in fit],dm.Vector3)
for attr,kind in [('texcoord$0',dm.Vector2),('normal$0',dm.Vector3),('tangent$0',dm.Vector4)]:
 dst[attr]=dm.make_array([kind(list(src[attr][src[attr+'Indices'][c]])) for c in corners],kind)
for attr in ('position$0','texcoord$0','normal$0','tangent$0'):dst[attr+'Indices']=dm.make_array(list(range(n)),int)
dst['jointCount']=1;dst['blendindices$0']=dm.make_array([0]*n,int);dst['blendweights$0']=dm.make_array([1.]*n,float);dst['flipVCoordinates']=src['flipVCoordinates'];material='models/invoker_rem/octarine35/octarine_core.vmat';face=dstmesh['faceSets'][0];face['faces']=dm.make_array([mapping[v] if v>=0 else -1 for v in faces['faces']],int);face['material']['mtlName']=material;dstmesh['faceSets']=dm.make_array([face],dm.Element);outdmx='models/invoker_rem/octarine35/octarine_core.dmx';out=content/outdmx;out.parent.mkdir(parents=True,exist_ok=True);doc.write(str(out),'binary',9)
modelpath='models/props_gameplay/soul_container/soul_container.vmdl';source=ROOT/'assets/v34_reference/deadlock'/modelpath;model=parse_kv3(source.read_text());renders=next(n for n in model['rootNode']['children'] if n['_class']=='RenderMeshList')['children']
for r in renders:r['filename']=outdmx
out=content/modelpath;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(source.read_text().splitlines()[0]+'\n'+serialize(model)+'\n')
textures=[]
for tag,name in [('color','hermit_crab_octarine_color_png_a0d48f2d.png'),('normal','hermit_crab_octarine_normal_png_ba326d0.png')]:
 dest=content/'materials/models/invoker_rem/octarine35'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/'assets/v35_reference'/name,dest);textures.append(dest.relative_to(content).as_posix())
mat='"Layer0"\n{\n "shader" "pbr.vfx"\n "F_USE_NPR_LIGHTING" "1"\n "F_USE_STATUS_EFFECTS_PROXY" "1"\n "TextureColor1" "'+textures[0]+'"\n "TextureNormal1" "'+textures[1]+'"\n "TextureRoughness1" "[0.58 0.58 0.58 0]"\n "TextureMetalness1" "[0.35 0.35 0.35 0]"\n "TextureAmbientOcclusion1" "[1 1 1 0]"\n}\n';(content/material).write_text(mat)
p['seeds']=[modelpath];p['container_model']=modelpath;p['container_material']=material;(ROOT/'config/runtime_v35_plan.json').write_text(json.dumps(p,indent=2));report={'source_model':'models/items/courier/hermit_crab/hermit_crab_octarine.vmdl_c','source_material':'materials/models/items/courier/hermit_crab/hermit_crab_octarine.vmat','actual_dota_geometry_not_icon_reconstruction':True,'source_component_vertices':n,'source_component_triangles':list(faces['faces']).count(-1),'uniform_scale':factor,'source_center':center.tolist(),'target_center':target_center.tolist(),'native_bounds_source':[target_lo.tolist(),target_hi.tolist()],'fitted_bounds_source':[fit.min(0).tolist(),fit.max(0).tolist()],'four_native_lod_slots_use_complete_core_mesh':True,'native_joint1_pivot_bind_and_physics_source_preserved':True,'shared_model_affects_all_heroes':True,'gameplay_tables_and_server_code_unchanged':True,'textures':textures,'live_growth_unverified':True};(ROOT/'config/v35_octarine_fit.json').write_text(json.dumps(report,indent=2));print('EXTRACTED/FITTED CORE',n,'vertices;',report['source_component_triangles'],'triangles; scale',factor)
