"""Isolated spin recovery, book corner guards and garment collision candidate."""
import copy,json,re,shutil,itertools
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk,save
old=json.loads((ROOT/'config/runtime_v39_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.40-air-recovery-collision',base='staging/v39_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_collision40'),game=str(sdk/'game/citadel_addons/invoker_rem_collision40'));content=Path(p['content']);game=Path(p['game']);content.mkdir(parents=True,exist_ok=True);shutil.copytree(ROOT/p['base'],game,dirs_exist_ok=True)
source=Path(json.loads((ROOT/'config/runtime_v37_plan.json').read_text())['content']);text=(source/p['hero_model']).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children']
for node in walk(doc):
 for value in node.values():
  if isinstance(value,str) and len(value)<240 and (source/value).is_file():
   target=content/value;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,target)
soft=next(n for n in nodes if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children'];affected=[]
for param in walk(soft):
 if param.get('_class')=='ClothParams':param.update(add_world_collision_radius=.15,default_ground_friction=.15,can_collide_with_world_hulls=True,can_collide_with_world_meshes=True,can_collide_with_world_capsule_and_spheres=True)
for n in cloth:
 if n['_class']=='ClothChain' and (n.get('name','').startswith('cape_') or any('iv_cloth_cape_' in j.get('joint_name','') for j in n.get('chain',{}).get('joints',[]))):
  for row in n['chain']['joints']:
   if row.get('simulate'):row['world_collision']=True;row['collision_radius']=max(.4,row.get('collision_radius',0));affected.append(row['joint_name'])
# A head-following convex hair envelope makes the simulated collar yield to the rigid hair.
cloth.append({'_class':'ClothNode','name':'head_hair_anchor40','cloth_node_root_bone':'head','is_static_node':True})
cloth.append({'_class':'ClothShapeCapsule','name':'hair_cape_guard40','parent_bone':'head','point0':[0.,-1.6,0.],'point1':[5.,-1.6,0.],'radius0':5.7,'radius1':5.7,'cloth_collision_layer0':True,'cloth_collision_layer1':True,'cloth_collision_layer2':True,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.})
# A rigid cloud around the closed book: corner spheres contact the floor; rods
# preserve the book instead of bending its mesh. Existing pillow_0 grip is untouched.
fit=json.loads((ROOT/'reports/v40_pillow_1_fit.json').read_text());lo=np.array(fit['min']);hi=np.array(fit['max']);points={'book_frame_x40':[4.,0.,0.],'book_frame_y40':[0.,4.,0.]};points.update({f'book_corner40_{i}':list(v) for i,v in enumerate(itertools.product(*zip(lo,hi)))})
common={'_class':'ClothNode','angles':[0.,0.,0.],'is_static_node':False,'allow_rotation':False,'lock_translation':False,'has_stray_radius':True,'stray_radius':3.,'stray_radius_relaxation_factor':1.,'gravity_z':0.,'goal_strength':.38,'goal_damping':0.,'mass':1.,'friction':.15,'has_world_collision':False,'collision_radius':.35}
root=copy.deepcopy(common);root.update(name='book_body_frame40',cloth_node_root_bone='pillow_1',origin=[0.,0.,0.],allow_rotation=True,transform_alignment=3,node_base_x0='pillow_1',node_base_x1='book_frame_x40',node_base_y0='pillow_1',node_base_y1='book_frame_y40');cloth.append(root)
for name,pos in points.items():
 n=copy.deepcopy(common);n.update(name=name,cloth_node_root_bone='pillow_1',origin=[float(v) for v in pos],has_world_collision=name.startswith('book_corner'));cloth.append(n)
allpoints={'pillow_1':[0.,0.,0.],**points}
for a,b in itertools.combinations(allpoints,2):
 soft['children'].append({'_class':'ClothSpring','name':f'book_rigid40_{a}_{b}','cloth_node_0':a,'cloth_node_1':b,'enable_advanced_parameters':True,'is_length_explicit':True,'min_length':float(np.linalg.norm(np.array(allpoints[a])-allpoints[b])),'max_length':float(np.linalg.norm(np.array(allpoints[a])-allpoints[b])),'stiffness':1.})
out=text.splitlines()[0]+'\n'+serialize(doc)+'\n';out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out);(content/p['hero_model']).write_text(out)
clip='models/invoker_rem/v10/double_jump.vnmclip';oldclip=sdk/'content/citadel_addons/invoker_rem_v10'/clip;cd=parse_kv3(oldclip.read_text());src=sdk/'content/citadel_addons/invoker_rem_v10'/cd['m_sourceFilename'];dest=content/cd['m_sourceFilename'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);cd.update(m_nStartFrame=0,m_nEndFrame=26)
for n in walk(cd):
 if n.get('m_flDuration',0)>26:n['m_flDuration']=26.
save(content/clip,cd)
sampling='models/heroes_wip/familiar/familiar.dmx';shutil.copy2(sdk/'content/citadel_addons/invoker_rem_v10'/sampling,content/sampling)
p['jump_graph']='animgraphs/animgraph2/hero/hero_jump_inair.vnmgraph+familiar.vnmgraph';p['jump_clip']=clip;p['seeds']=[p['hero_model'],clip,p['jump_graph']];p['compile_sources']=[p['hero_model'],clip];(ROOT/'config/runtime_v40_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v40_collision_authoring.json').write_text(json.dumps({'cape_world_collision_bones':affected,'book_points':allpoints,'book_corner_radius_source_units':.35,'book_animation_stray_limit_source_units':3.,'book_root_simulated':'pillow_1','book_grip_unchanged':'pillow_0','book_zero_gravity_animation_follow':True,'hair_cape_guard':cloth[-12] if False else 'head-attached capsule','spin_source_end_frame':26,'spin_source_rate_unchanged':True},indent=2));print('AUTHORED',len(affected),'cape nodes;',len(points),'book supports; spin 27 frames')
