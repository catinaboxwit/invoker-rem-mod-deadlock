import json,re,subprocess,copy,shutil
from runtime_common import ROOT,parse_kv3,save
SDK=ROOT.parent/'tools/Reduced_CSDK_13';CONTENT=SDK/'content/citadel_addons/invoker_rem_v9';GAME=SDK/'game/citadel_addons/invoker_rem_v9'
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe';VPK=r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'
shutil.copytree(ROOT/'staging/content',CONTENT,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.vnmgraph','*.vnmclip','*.vnmskel'))
source=ROOT/'staging/v9_stock_source/familiar.vnmskel';doc=parse_kv3(source.read_text())
doc['m_sourceFileName']='models/heroes_wip/familiar/familiar.dmx'
assert not doc.get('m_floatChannelSets')
save(CONTENT/'models/heroes_wip/familiar/familiar.vnmskel',doc)
shutil.copy2(ROOT/'staging/content/models/heroes_wip/familiar/familiar.dmx',CONTENT/'models/heroes_wip/familiar/familiar.dmx')
inventory=json.loads((ROOT/'reports/runtime_graph_inventory.json').read_text())
refs=sorted({r['path'] for info in inventory.values() for r in info['references'] if '.vnmclip' in r['path']})
mapping={'n':1,'ne':2,'e':3,'se':4,'s':1,'sw':5,'w':6,'nw':2}
tasks=[]
for path in refs:
 base=path.rsplit('/',1)[-1].removesuffix('.vnmclip');action=None
 match=re.fullmatch(r'(weapon|ability|item)_run_(n|ne|e|se|s|sw|w|nw)',base)
 if match:action=f'Invoker_Run_{mapping[match[2]]:02}'
 if base in ('weapon_stand_idle','weapon_stand_idle_long','out_of_combat_stand_idle','ability_stand_idle','weapon_run_center','ability_run_center'):action='Invoker_Idle_Claw_Orbs'
 if action:tasks.append({'override':path,'template':path,'action':action})
shoot='models/heroes_wip/familiar/clips/shoot_idle.vnmclip'
for i in range(1,8):tasks.append({'override':f'models/invoker_rem/v9/ranged_{i:02}.vnmclip','template':shoot,'action':f'Invoker_Ranged_{i:02}'})
tasks.append({'override':'models/invoker_rem/v9/double_jump.vnmclip','template':'models/heroes_wip/familiar/clips/jump_ground.vnmclip','action':'Invoker_DoubleJump_Tornado'})
cache=ROOT/'assets/rem/v9_clip_templates';cache.mkdir(exist_ok=True)
for row in tasks:
 base=row['template'].rsplit('/',1)[-1];binary=cache/(base+'_c');template=cache/base
 if not binary.exists():subprocess.run([str(CLI),'-i',VPK,'-f',row['template']+'_c','-o',str(binary)],capture_output=True,check=True)
 if not template.exists():subprocess.run([str(CLI),'-i',VPK,'-f',row['template']+'_c','-d','-o',str(template)],capture_output=True,check=True)
 raw=subprocess.check_output([str(CLI),'-i',str(binary),'-b','DATA'],encoding='utf-8')
 frames=int(re.search(r'm_nNumFrames = (\d+)',raw)[1]);duration=float(re.search(r'm_flDuration = ([\d.]+)',raw)[1]);fps=(frames-1)/duration
 assert frames>1 and duration>0
 key=f'{row["action"]}_{frames}_{round(fps,4)}'.replace('.','_')
 row.update(frames=frames,duration=duration,fps=fps,dmx=f'models/invoker_rem/v9/{key}.dmx')
 clip=parse_kv3(template.read_text());clip['m_sourceFilename']=row['dmx'];clip['m_animationSkeletonName']='models/heroes_wip/familiar/familiar.vnmskel'
 # Preserve original additive mode and event tracks. No new float channels.
 save(CONTENT/row['override'],clip)
(ROOT/'config/runtime_v9_plan.json').write_text(json.dumps({'content':str(CONTENT),'game':str(GAME),'clips':tasks,'sampling_skeleton_override':False,'run_variant_selection':'Six Persona cycles distributed across directional stock slots.'},indent=2))
print('V9 PLAN',len(tasks),'clip slots;',len({r['dmx'] for r in tasks}),'unique baked sources',flush=True)
