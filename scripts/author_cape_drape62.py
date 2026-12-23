"""Free the hanging cape physics and include its layer in the flat floor guard."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm

old=json.loads((ROOT/'config/runtime_v61_plan.json').read_text());p=copy.deepcopy(old)
sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.62-cape-drape',base='staging/v61_compiled',payload='staging/v62_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_capedrape62'),game=str(sdk/'game/citadel_addons/invoker_rem_capedrape62'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True)
rel='models/invoker_rem/personacape60/proxy_4.dmx';d=dm.load(str(source/rel));v=next(e for e in d.elements if e.type=='DmeMesh')['currentState']
enabled=np.array(v['cloth_enable$0'])>.5;points=np.array(v['position$0']);dist=np.linalg.norm(points[:,None]-points[~enabled][None,:],axis=2).min(1)*.0254
release=np.clip((dist-.08)/.4,0,1);goal=.25*(1-release)+.08*release;drag=.16*(1-release)+.10*release
changes={}
for key,values in [('cloth_goal_strength_v2$0',goal),('cloth_drag$0',drag),('cloth_gravity$0',np.full(len(points),475.2)),('cloth_ground_collision$0',np.ones(len(points))),('cloth_collision_radius$0',np.full(len(points),.4))]:
 before=np.array(v[key]);after=before.copy();after[enabled]=values[enabled];v[key]=dm.make_array(after.tolist(),float);changes[key]={'before':before.tolist(),'after':after.tolist()}
d.write(str(content/rel),'binary',9)
path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text)
floor=next(n for n in walk(doc) if n.get('_class')=='ClothShapeBox' and n.get('name')=='cape_foot_plane41');floor['cloth_collision_layer3']=True
# Keep all other source nodes and proxy settings intact.
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n')
shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True)
(ROOT/'config/runtime_v62_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build62';out.mkdir(exist_ok=True)
(out/'authoring.json').write_text(json.dumps({'base_build':61,'geometry_and_binds_unchanged':True,'moving_cape_points':int(enabled.sum()),'changes':changes,'floor_guard':floor,'floor_guard_follows_root_not_terrain':True,'native_game_tested':False},indent=2))
print('AUTHORED62: 28 moving cape points; flat guard now includes cape layer')
