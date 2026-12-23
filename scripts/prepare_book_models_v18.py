"""Build bookmark native dynamics and isolated dragon-helper AG2 sources."""
import copy,importlib.util,json,math,re,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,save,walk
plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());CONTENT=Path(plan['content']);SDK=ROOT.parent/'tools/Reduced_CSDK_13'
book=json.loads((ROOT/'config/v18_book_authoring.json').read_text());order=book['bookmark_bones']
spec=importlib.util.spec_from_file_location('dm_book18',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
def euler(q):
 x,y,z,w=q;return [math.degrees(math.asin(max(-1,min(1,-2*(x*z-y*w))))),math.degrees(math.atan2(2*(x*y+z*w),1-2*(y*y+z*z))),math.degrees(math.atan2(2*(y*z+x*w),1-2*(x*x+y*y)))]
def rebuild_skeleton(nodes,dmx,tail_only=False):
 old=next((n for n in nodes if n['_class']=='Skeleton'),{'_class':'Skeleton','children':[]})
 original={n['name']:copy.deepcopy(n) for n in walk(old) if n.get('_class')=='Bone'}
 doc=dm.load(str(dmx));normalize=lambda name:name.replace('$cloth_','_cloth_')
 joints={normalize(e.name):e for e in doc.elements if e.type=='DmeJoint'}
 parent={normalize(c.name):normalize(e.name) for e in joints.values() for c in e.get('children',[]) if c.type=='DmeJoint'}
 built={}
 for name,joint in joints.items():
  n=original.get(name,{'_class':'Bone','name':name,'do_not_discard':True})
  if not tail_only or name.startswith('iv_tail_') or name not in original:
   n['origin']=list(joint['transform']['position']);n['angles']=euler(joint['transform']['orientation'])
  n['children']=[];built[name]=n
 roots=[]
 for name,n in built.items():
  if name in parent:built[parent[name]]['children'].append(n)
  else:roots.append(n)
 old['children']=roots;nodes[:]=[n for n in nodes if n['_class']!='Skeleton'];nodes.append(old)
 return built
def write_model(path,doc,header):
 text=serialize(doc)
 # Explicit typed resource names in game-data fields must survive parsing.
 text=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',text)
 out=CONTENT/path;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(header+'\n'+text+'\n')
base=SDK/'content/citadel_addons/invoker_rem_shot16'/plan['hero_model'];text=base.read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children']
next(n for n in nodes if n['_class']=='RenderMeshList')['children'].append({'_class':'RenderMeshFile','name':'closed_book','filename':plan['native_case_dmx']})
# Match Rem & Relaxation: a closed rigid prop on the stock pillow bones.
# Keep all anatomical/sleeve/cape bind declarations unchanged, and remove
# only the previous dragon/bookmark soft-body chain and its collision core.
soft=next(n for n in nodes if n['_class']=='Softbody')
cloth=next(n for n in soft['children'] if n.get('_class')=='Folder' and n.get('name')=='cloth')['children']
cloth[:]=[n for n in cloth if n.get('name') not in ('dragon_native_volumetric_tail','dragon_body_core')]
soft['children'][:]=[n for n in soft['children'] if n.get('name')!='dragon_tail_core_separation']
write_model(plan['hero_model'],doc,text.splitlines()[0])

# The helper owns its new sampling skeleton. Rem's hero skeleton and graph
# references remain stock and the public helper skeleton path is untouched.
save(CONTENT/plan['helper_skeleton'],{'m_sourceFileName':plan['helper_dmx'],'m_rootBoneName':'root_motion','m_flGlobalScale':1.,'m_bIsAttachableProp':False,'m_secondarySkeletons':[],'m_highLODBones':[],'m_boneMaskSetDefinitions':[]})
for kind in ('idle','run'):
 save(CONTENT/plan['helper_'+kind],{'m_sourceFilename':plan['helper_'+kind+'_dmx'],'m_animationSkeletonName':plan['helper_skeleton'],'m_additiveType':'None','m_bonesToSampleInModelSpace':[],'m_eventTracks':[]})
graph=parse_kv3((ROOT/'assets/v18_reference/animgraphs/animgraph2/hero/familiar/familiar_helper.vnmgraph').read_text());count=0
for row in walk(graph):
 if 'm_clip' in row:
  row['m_clip']=plan['helper_run'] if row['m_clip'].endswith('familiar_helper_run.vnmclip') else plan['helper_idle'];count+=1
 if 'm_skeleton' in row:row['m_skeleton']=plan['helper_skeleton']
save(CONTENT/plan['helper_graph'],graph)
source=ROOT/'assets/rem/helper/npc/familiar_helper_npc.vmdl';text=source.read_text();helper=parse_kv3(text);hn=helper['rootNode']['children']
next(n for n in hn if n['_class']=='RenderMeshList')['children']=[{'_class':'RenderMeshFile','name':'normal_forged_spirit','filename':plan['helper_dmx']}]
hn[:]=[n for n in hn if n['_class'] not in ('AnimationList','NmSkeletonList','AnimGraph2List','MaterialGroupList','BodyGroupList')]
hn.extend([{'_class':'NmSkeletonList','children':[{'_class':'NmSkeletonReference','filename':plan['helper_skeleton']}]},
 {'_class':'AnimGraph2List','children':[{'_class':'DefaultAnimGraph2','filename':plan['helper_graph']}]},
 {'_class':'AnimationList','children':[{'_class':'AnimFile','name':'forge_spirit_idle','source_filename':plan['helper_idle_dmx'],'looping':True,'fade_in_time':.2,'fade_out_time':.2,'delta':False,'worldSpace':False,'hidden':False}]}])
for n in hn:
 if n['_class']=='GameDataList':n['children'][:]=[r for r in n['children'] if r.get('game_class')!='particle_cfg']
# Infer this standalone rig directly from its DMX. Explicit local-joint
# overrides omit the imported rig's object-space fit and misalign clip bind.
hn[:]=[n for n in hn if n['_class']!='Skeleton']
for kind in ('helper_model','helper_ui'):write_model(plan[kind],helper,text.splitlines()[0])

loose_source=ROOT/'assets/v18_reference/stock_loose_pillow/familiar_pillow.vmdl';loose_text=loose_source.read_text();loose=parse_kv3(loose_text)
loose_nodes=loose['rootNode']['children'];next(n for n in loose_nodes if n['_class']=='RenderMeshList')['children']=[{'_class':'RenderMeshFile','name':'closed_book','filename':plan['loose_book_dmx']}]
for file in loose_source.parent.glob('*.dmx'):
 target=CONTENT/Path(plan['loose_book_model']).parent/file.name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
write_model(plan['loose_book_model'],loose,loose_text.splitlines()[0])

# Reuse the tested Persona/dragon/orb materials. Add only the tome and ribbon.
tex=CONTENT/'materials/models/invoker_rem/textures';tex.mkdir(parents=True,exist_ok=True)
for suffix,glob in [('color','*color*.png'),('normal','*normal*.png')]:
 source=next((ROOT/'assets/invoker_persona/parts/invoker_kid_book').glob(glob));shutil.copy2(source,tex/f'book18_{suffix}.png')
mat=CONTENT/'models/invoker_rem/invoker_kid_book.vmat'
mat.write_text('"Layer0"\n{\n "shader" "pbr.vfx"\n "F_USE_NPR_LIGHTING" "1"\n "F_USE_STATUS_EFFECTS_PROXY" "1"\n "F_RENDER_BACKFACES" "1"\n "TextureColor1" "materials/models/invoker_rem/textures/book18_color.png"\n "TextureNormal1" "materials/models/invoker_rem/textures/book18_normal.png"\n "TextureRoughness1" "[0.75 0.75 0.75 0]"\n "TextureMetalness1" "[0 0 0 0]"\n "TextureAmbientOcclusion1" "[1 1 1 0]"\n}\n')
(CONTENT/'models/invoker_rem/invoker_bookmark.vmat').write_text('"Layer0"\n{\n "shader" "pbr.vfx"\n "F_USE_NPR_LIGHTING" "1"\n "F_USE_STATUS_EFFECTS_PROXY" "1"\n "TextureColor1" "[0.24 0.025 0.08 0]"\n "TextureRoughness1" "[0.8 0.8 0.8 0]"\n "TextureMetalness1" "[0 0 0 0]"\n "TextureAmbientOcclusion1" "[1 1 1 0]"\n}\n')
(ROOT/'reports/v18_model_preparation.json').write_text(json.dumps({'helper_clip_nodes_rewired':count,'book_static_reference':book.get('reference_mod'),'hero_skeleton_unchanged_names':True,'separate_helper_skeleton':plan['helper_skeleton'],'summoned_orb_particles_disabled':True},indent=2))
print('PREPARED book dynamics, 2 helper clips,',count,'helper graph clip nodes, normal NPC/UI models and book materials')
