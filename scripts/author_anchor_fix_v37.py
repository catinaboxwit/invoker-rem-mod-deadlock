"""Replace sibling/root CP writes with explicit downstream guide publication."""
import copy,json,re,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
old=json.loads((ROOT/'config/runtime_v36_plan.json').read_text());p=copy.deepcopy(old);p.update(version='0.1.0-runtime-test.37-orb-anchor-fix',base='staging/v36_compiled',content=str(ROOT.parent/'tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_anchor37'),game=str(ROOT.parent/'tools/Reduced_CSDK_13/game/citadel_addons/invoker_rem_anchor37'))
source=Path(old['content']);content=Path(p['content']);game=Path(p['game']);shutil.copytree(ROOT/p['base'],game,dirs_exist_ok=True)
header=(source/p['hero_model']).read_text().splitlines()[0];hero=parse_kv3((source/p['hero_model']).read_text());nodes=hero['rootNode']['children'];hook=next(g for g in next(n for n in nodes if n['_class']=='GameDataList')['children'] if g.get('name')=='persona_hand_orbit22');hook['game_keys']['attachment_point']='iv_orb_cluster22'
# Copy only directly referenced authoring files; all unchanged compiled
# dependencies are already present in the isolated addon game directory.
for node in walk(hero):
 for value in node.values():
  if isinstance(value,str) and (source/value).is_file():
   target=content/value;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,target)
def write(path,data,head):
 target=content/path;target.parent.mkdir(parents=True,exist_ok=True);text=head+'\n'+serialize(data)+'\n';text=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',text);text=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',text);target.write_text(text)
write(p['hero_model'],hero,header)
particlepaths=[n for n in old['seeds'] if n.endswith('.vpcf')];docs={n:parse_kv3((source/n).read_text()) for n in particlepaths};heads={n:(source/n).read_text().splitlines()[0] for n in particlepaths};fxbase='particles/invoker_rem/reading36/';rootpath='particles/invoker_rem/hand22/hand_orbit.vpcf';groups={n:100+i for i,n in enumerate(sorted(docs))}
def childref(path):return {'m_ChildRef':path}
def forward(sourcecp,destcp,child,orientation=False):return {'_class':'C_OP_SetParentControlPointsToChildCP','m_nChildGroupID':groups[child],'m_nChildControlPoint':destcp,'m_nNumControlPoints':1,'m_nFirstSourcePoint':sourcecp,'m_bSetOrientation':orientation}
# CP0 is the actual, previously working hand attachment. It becomes CP10 in
# the chain without any particle/hitbox lookup. Every remaining guide has one
# child and publishes its particle to that child, never to a sibling or root.
root=docs[rootpath];root['m_Children']=[childref(fxbase+'guide_1.vpcf')];root['m_PreEmissionOperators']=[forward(0,10,fxbase+'guide_1.vpcf')];root['m_controlPointConfigurations']=[{'m_name':'preview','m_drivers':[{'m_iControlPoint':0,'m_iAttachType':'PATTACH_POINT_FOLLOW','m_entityName':'self','m_attachmentName':'iv_orb_cluster22'}]}]
for i,cp in ((1,11),(2,12),(3,13),(4,16)):
 path=fxbase+f'guide_{i}.vpcf';d=docs[path];child=fxbase+(f'guide_{i+1}.vpcf' if i<4 else 'layout.vpcf');d['m_Children']=[childref(child)];inherited=[10]+list(range(11,cp if i<4 else 14));d['m_PreEmissionOperators']=[forward(n,n,child) for n in inherited];d['m_Operators']=[d['m_Operators'][0],{'_class':'C_OP_SetChildControlPoints','m_nChildGroupID':groups[child],'m_nFirstControlPoint':cp,'m_nNumControlPoints':1,'m_nFirstSourcePoint':{'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':0},'m_bSetOrientation':False}]
# Explicitly hand the computed center, rotation and scale to each orbit, then
# each orbit hands its computed CP3 and scale to every model/effect child.
layout=docs[fxbase+'layout.vpcf']
for child in layout['m_Children']:
 path=child['m_ChildRef'];layout['m_PreEmissionOperators'].extend([forward(4,4,path,True),forward(15,15,path)])
for name,d in docs.items():
 if name in (rootpath,fxbase+'layout.vpcf') or '/guide_' in name:continue
 if name.endswith('_orbit.vpcf'):
  # CSDK 13 upgrades these legacy fields into m_transformInput. Supplying
  # only the modern field is silently overwritten by its default upgrade,
  # which left Test.36 offsets at the floor/world origin.
  d['m_PreEmissionOperators'][0].update(m_nHeadLocation=4,m_bUseWorldLocation=False,m_bOrient=True)
 for child in d.get('m_Children',[]):
  path=child['m_ChildRef'];d.setdefault('m_PreEmissionOperators',[]).extend([forward(3,3,path),forward(15,15,path)])
for name,d in docs.items():
 d['m_nGroupID']=groups[name]
 for child in d.get('m_Children',[]):child['m_ChildRef']='RES:'+child['m_ChildRef']
 write(name,d,heads[name])
# guide_0 is now unused and deliberately left byte-identical in the inherited
# payload; keeping it avoids needless deletion of an existing resource.
p['seeds']=[p['hero_model']]+[n for n in particlepaths if n!=fxbase+'guide_0.vpcf'];(ROOT/'config/runtime_v37_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v37_anchor_flow.json').write_text(json.dumps({'base':old['version'],'root_attachment':'iv_orb_cluster22','hand_CP':10,'guide_chain':[fxbase+f'guide_{i}.vpcf' for i in range(1,5)]+[fxbase+'layout.vpcf'],'particle_group_ids':groups,'explicit_parent_to_child_CP_forwarding':True,'no_sibling_to_root_CP_writes':True,'no_mesh_constraint_animation_or_physics_changes':True,'native_game_test_pending':True},indent=2));print('AUTHORED',len(p['seeds']),'resources')
