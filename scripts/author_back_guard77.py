"""Restore75 exactly; add rear cloth guards fitted to animated shirt samples."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds,euler
from cloth_pose46 import Gltf
from garment_frames47 import bind_world,native_pose_bank
from scipy.spatial.transform import Rotation
old=json.loads((ROOT/'config/runtime_v75_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.77-back-shirt-guard',base='staging/v75_compiled',payload='staging/v77_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_guard77'),game=str(sdk/'game/citadel_addons/invoker_rem_guard77'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True)
g=Gltf(ROOT/'assets/compiled_review/v75_garments.gltf');body=next(x for x in g.primitives if x['material']=='invoker_kid_body' and len(x['positions'])>2000);sk=json.loads((ROOT/'reports/v75_model.json').read_text())['m_modelSkeleton'];nb=bind_world(sk);frame=nb[sk['m_boneName'].index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);rest=(frame@np.c_[body['positions'],np.ones(len(body['positions']))].T).T[:,:3];torso=np.array([g.nodes[j]['name'] in ('pelvis','spine_0','spine_1','spine_2','spine_3','neck_0') for j in body['joints']]);weight=(torso[body['ids']]*body['weights']).sum(1)
bank=[]
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_crouch_idle','ability_stand_cast','melee_quick_1','out_of_combat_stand_idle'):
 end=max(float(g.acc(x['input'])[-1,0]) for x in g.anim[clip]['samplers'])
 for time in np.linspace(0,end,5):
  world=g.worlds(clip,time);points=(frame@np.c_[g.pose(body,world),np.ones(len(body['positions']))].T).T[:,:3];poses=native_pose_bank(g,sk,world);bank.append((clip,float(time),points,poses))
d=dm.load(str(content/p['hero_dmx']));j,parents=hierarchy(next(e for e in d.elements if e.type=='DmeModel'));bind=worlds(j,parents);path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text);cloth=next(n for n in walk(doc) if n.get('_class')=='Softbody');panels=[]
for row,(parent,zlo,zhi) in enumerate([('spine_0',.455,.585),('spine_1',.57,.685),('spine_2',.67,.785),('spine_3',.77,.875)]):
 for col,(ylo,yhi) in enumerate([(-.24,-.065),(-.08,.08),(.065,.24)]):
  bone=sk['m_boneName'].index(parent);ids=np.flatnonzero((weight>.8)&(rest[:,0]<-.13)&(rest[:,1]>=ylo-.01)&(rest[:,1]<=yhi+.01)&(rest[:,2]>=zlo-.01)&(rest[:,2]<=zhi+.01));assert len(ids)>3,(row,col,len(ids));samples=[]
  for clip,time,points,poses in bank:samples.extend(((nb[bone]@np.linalg.inv(poses[bone])@np.c_[points[ids],np.ones(len(ids))].T).T[:,:3]).tolist())
  samples=np.array(samples);rear=float(samples[:,0].min()-.035);depth=.48;center=np.array([rear+depth/2,(ylo+yhi)/2,(zlo+zhi)/2]);framebox=np.eye(4);framebox[:3,3]=center/.0254;local=np.linalg.inv(bind[parent])@framebox;name=f'rear_shirt77_{row}_{col}';shape={'_class':'ClothShapeBox','name':name,'parent_bone':parent,'origin':local[:3,3].tolist(),'angles':euler(Rotation.from_matrix(local[:3,:3]).as_quat()),'dimensions':(np.array([depth,yhi-ylo,zhi-zlo])/.0254).tolist(),'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.0};cloth['children'].append(shape);panels.append({'name':name,'parent':parent,'source_vertex_ids':ids.tolist(),'shirt_samples':len(samples),'rear_surface_native_m':rear,'rear_margin_m':.035,'bind_center_m':center.tolist(),'dimensions_m':[depth,yhi-ylo,zhi-zlo],'source_shape':shape})
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n');shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v77_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build77';out.mkdir(exist_ok=True);(out/'authoring.json').write_text(json.dumps({'base_build':75,'undoes_build76_mesh_move_and_rotation':True,'all_source_mesh_files_identical75':True,'fit_poses':len(bank),'panels':panels,'rear_cloth_mask':64,'native_game_tested':False},indent=2));print('AUTHORED77 restored75;12 rear guard panels fitted to35poses')
