"""Apply the saved preview placement in inverse idle skin space."""
import copy,json,shutil,sys,hashlib
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
sys.path.insert(0,str(ROOT/'preview'))
from server import validate_layout
file=max((ROOT/'preview/layouts').glob('cape-layout-build73-*.json'),key=lambda x:x.stat().st_mtime_ns)
layout=validate_layout(json.loads(file.read_text()));assert layout['base_build']==73
old=json.loads((ROOT/'config/runtime_v73_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.74-saved-cape-layout',base='staging/v73_compiled',payload='staging/v74_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_layout74'),game=str(sdk/'game/citadel_addons/invoker_rem_layout74'))
assert hashlib.sha256((ROOT/p['base']/(p['hero_model']+'_c')).read_bytes()).hexdigest()==layout['model_sha256']
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True)
g=Gltf(ROOT/'assets/compiled_review/v73_garments.gltf');gp=next(x for x in g.primitives if x['material']=='persona_cape60');pose=g.worlds('weapon_stand_idle',0)
s=json.loads((ROOT/'reports/v73_model.json').read_text())['m_modelSkeleton'];frame=bind_world(s)[s['m_boneName'].index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);units=np.eye(4);units[:3,:3]*=.0254;to_gltf=np.linalg.inv(frame)@units
palette={g.nodes[j]['name']:pose[j]@gp['bind'][k] for k,j in enumerate(gp['joints'])}
deltas={name:np.array([-v['z'],v['x'],v['y']])/.0254/100 for name,v in layout['parts'].items()}
def move(doc,mesh,ids,label):
 names=[j.name for j in next(e for e in doc.elements if e.type=='DmeModel')['jointList']];seen=set();shifts=None
 for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
  if id(state) in seen:continue
  seen.add(id(state));points=np.array(state['position$0']);weights=np.array(state['blendweights$0']).reshape(-1,int(state['jointCount']));joints=np.array(state['blendindices$0']).reshape(weights.shape)
  changes=[]
  for i in ids:
   motion=sum(float(w)*palette[names[int(j)]] for j,w in zip(joints[i],weights[i]) if w>1e-9);native=np.linalg.inv(to_gltf)@motion@to_gltf;change=np.linalg.solve(native[:3,:3],deltas[label]);points[i]+=change;changes.append(change)
  state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in points],dm.Vector3)
  if shifts is None:shifts=np.array(changes)
 return shifts
d=dm.load(str(source/old['hero_dmx']));meshes={e.name:e for e in d.elements if e.type=='DmeMesh'};parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];rows=[]
for part in parts:
 label='short' if part['component']==0 else 'long';mesh=meshes['DetachedShort72' if label=='short' else 'PersonaCape60_Main'];shift=move(d,mesh,part['ids'],label);rows.append({'component':part['component'],'ids':part['ids'],'source_offsets':shift.tolist()})
d.write(str(content/p['hero_dmx']),'binary',9)
q=dm.load(str(source/'models/invoker_rem/personacape60/proxy_4.dmx'));qm=next(e for e in q.elements if e.type=='DmeMesh')
proxy=[]
for label,ids in [('short',np.arange(10,26)),('long',np.r_[0:10,26:36])]:proxy.append({'part':label,'ids':ids.tolist(),'source_offsets':move(q,qm,ids,label).tolist()})
q.write(str(content/'models/invoker_rem/personacape60/proxy_4.dmx'),'binary',9)
# The entire short piece uses one support, so its bind-space shift is rigid.
short_delta=np.array(rows[0]['source_offsets']);assert np.ptp(short_delta,axis=0).max()<1e-7
js,parents=hierarchy(next(e for e in d.elements if e.type=='DmeModel'));world=worlds(js,parents)
path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text);guards=[]
for node in walk(doc):
 if node.get('_class')=='ClothShapeBox' and node.get('name','').startswith('inner64_barrier_'):
  parent=node['parent_bone'];local=np.linalg.solve(world[parent][:3,:3],short_delta[0]);node['origin']=(np.array(node['origin'])+local).tolist();guards.append(node['name'])
assert len(guards)==6
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n')
shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v74_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build74';out.mkdir(exist_ok=True)
(out/'authoring.json').write_text(json.dumps({'base_build':73,'layout_file':str(file.relative_to(ROOT)),'layout':layout,'reference_pose':'weapon_stand_idle@0','parts':rows,'proxy_parts':proxy,'moved_short_guards':guards,'native_game_tested':False},indent=2));print('AUTHORED74',layout['parts'])
