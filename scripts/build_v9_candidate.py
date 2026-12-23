"""Compile clip replacements against the stock sampling contract; package test.9."""
import json,re,subprocess,shutil,hashlib,zipfile,sys
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from package_dmm import pack
plan=json.loads((Path(sys.argv[sys.argv.index('--plan')+1]) if '--plan' in sys.argv else ROOT/'config/runtime_v9_plan.json').read_text());content=Path(plan['content']);game=Path(plan['game']);SDK=ROOT.parent/'tools/Reduced_CSDK_13';CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe';tag=plan.get('build_tag','v9');namespace=plan.get('namespace','v9');report_prefix=plan.get('report_prefix','runtime_test9')
base=ROOT/'staging/diagnostics/stock-motion';model='models/heroes_wip/familiar/familiar_wip.vmdl_c'
for p in base.rglob('*_c'):
 dest=game/p.relative_to(base);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
def read(path):
 raw=subprocess.check_output([str(CLI),'-i',str(path),'-b','DATA'],encoding='utf-8').split('--- Data for block "DATA" ---')[1]
 return parse_kv3(re.sub(r'#\[.*?\]','[]',raw,flags=re.S))
def compile_step(label,path):
 log=ROOT/f'reports/{tag}_{label}_compile.log'
 with log.open('w',encoding='utf-8') as f:
  run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(path),'-game',str(SDK/'game/citadel'),'-nop4'],stdout=f,stderr=subprocess.STDOUT)
 assert run.returncode==0 and not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation|loses value information',log.read_text(),re.I),str(log)
 print('COMPILED',label,flush=True)
compile_step('stock_skeleton',content/'models/heroes_wip/familiar/familiar.vnmskel')
stock=read(ROOT/'assets/rem/patch_20261105/familiar.vnmskel_c');built=read(game/'models/heroes_wip/familiar/familiar.vnmskel_c')
assert built['m_boneIDs']==stock['m_boneIDs'] and built['m_parentIndices']==stock['m_parentIndices']
assert built['m_numBonesToSampleAtLowLOD']==stock['m_numBonesToSampleAtLowLOD']==49
assert not built['m_floatChannelSets'] and len(built['m_maskDefinitions'])==len(stock['m_maskDefinitions'])
compile_step('stock_slots',content/'models/heroes_wip/familiar/clips/*.vnmclip')
compile_step('custom_slots',content/f'models/invoker_rem/{namespace}/*.vnmclip')
for i,row in enumerate(plan['leaf_graphs']):
 compile_step('leaf_'+str(i),content/row['source'])
 src=game/row['compiled'];assert src.exists(),str(src)
 dst=game/row['override'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
checks=[]
for row in plan['clips']:
 compiled=read(game/(row['override']+'_c'));template=read(ROOT/'assets/rem/v9_clip_templates'/(Path(row['template']).name+'_c'))
 assert compiled['m_nNumFrames']==row['frames'],(row['override'],compiled['m_nNumFrames'],row['frames'])
 assert abs(compiled['m_flDuration']-row['duration'])<1e-4,(row['override'],compiled['m_flDuration'],row['duration'])
 assert compiled['m_bIsAdditive']==template['m_bIsAdditive'],row['override']
 assert not compiled['m_floatChannelData'],row['override']
 assert compiled['m_skeleton']=='models/heroes_wip/familiar/familiar.vnmskel'
 assert compiled.get('m_events',[])==template.get('m_events',[]),(row['override'],'event mismatch')
 checks.append({'path':row['override'],'action':row['action'],'frames':row['frames'],'duration':compiled['m_flDuration'],'additive':compiled['m_bIsAdditive'],'events_preserved':True})
graphs=[]
for row in plan['leaf_graphs']:
 data=read(game/row['override']);assert data['m_skeleton']=='models/heroes_wip/familiar/familiar.vnmskel'
 if 'hero_shoot' in row['override']:
  for i in range(1,8):assert f'models/invoker_rem/{namespace}/ranged_{i:02}.vnmclip' in data['m_resources']
  assert sum(n['_class']=='CNmParameterizedClipSelectorNode::CDefinition' for n in data['m_nodes'])==5
 else:
  assert f'models/invoker_rem/{namespace}/double_jump.vnmclip' in data['m_resources']
  assert 'models/heroes_wip/familiar/clips/jump_ground.vnmclip' in data['m_resources']
 graphs.append({'override':row['override'],'variation':data['m_variationID'],'compiled_node_count':len(data['m_nodes'])})
payload=ROOT/plan.get('payload','staging/v9_compiled');owned={p.relative_to(base).as_posix() for p in base.rglob('*_c')}|{r['override']+'_c' for r in plan['clips']}|{r['override'] for r in plan['leaf_graphs']}
# Additive compilation generates referenced non-additive companion clips.
# They must travel with the parent clips even though they are not replacements.
queue=list(owned-{p.relative_to(base).as_posix() for p in base.rglob('*_c')})
while queue:
 path=queue.pop();summary=subprocess.check_output([str(CLI),'-i',str(game/path)],encoding='utf-8')
 for dep in re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',summary,re.M):
  child=dep+'_c'
  if dep.startswith(f'models/invoker_rem/{namespace}/') and child not in owned:
   assert (game/child).exists(),child
   owned.add(child);queue.append(child)
if payload.exists():assert {p.relative_to(payload).as_posix() for p in payload.rglob('*_c')}<=owned
assert not any(p.endswith('.vnmskel_c') for p in owned)
assert {p for p in owned if p.endswith('.vnmgraph_c')}=={r['override'] for r in plan['leaf_graphs']}
for p in sorted(owned):
 dest=payload/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(game/p,dest)
assert (payload/model).read_bytes()==(base/model).read_bytes()
version=plan.get('version','0.1.0-runtime-test.9');vpk=ROOT/'dist'/('young_invoker_rem_'+version+'.vpk');resources=pack(payload,vpk)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf-8');assert 'Success.' in verify
(ROOT/f'reports/{report_prefix}_vpk_verify.log').write_text(verify)
report={'passed':True,'version':version,'stock_main_model_byte_identical_to_working_A':True,'no_sampling_skeleton_override':True,'main_control_aim_melee_graphs_stock':True,'clips':checks,'leaf_graphs':graphs,'compiled_resources':len(resources),'game_tested':False,'published':False,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest()}
(ROOT/f'reports/{report_prefix}_audit.json').write_text(json.dumps(report,indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps({**report,'resources':resources},indent=2))
print('PACKAGED',vpk.with_suffix('.zip'),flush=True)
