import ast,struct,subprocess,json,re,hashlib,zipfile,sys
from concurrent.futures import ThreadPoolExecutor
from runtime_common import ROOT,parse_kv3
from pathlib import Path
LIVE=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk');CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
tree=ast.parse((ROOT/'scripts/stage_compiled_candidate.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='base_resources');scope={'LIVE':LIVE,'struct':struct};exec(compile(ast.Module(body=[fn],type_ignores=[]),'vpk_index','exec'),scope);stock=scope['base_resources']()
plan=json.loads((Path(sys.argv[sys.argv.index('--plan')+1]) if '--plan' in sys.argv else ROOT/'config/runtime_v9_plan.json').read_text());version=plan.get('version','0.1.0-runtime-test.9');prefix=plan.get('report_prefix','runtime_test9');tag=plan.get('build_tag','v9');namespace=plan.get('namespace','v9');payload=ROOT/plan.get('payload','staging/v9_compiled');vpk=ROOT/'dist'/('young_invoker_rem_'+version+'.vpk');manifest=json.loads(vpk.with_suffix('.manifest.json').read_text());owned={r['path'] for r in manifest['resources']};missing=set();external=set()
def inspect_resource(row):
 p=payload/row['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
 raw=subprocess.check_output([str(CLI),'-i',str(p)],encoding='utf-8')
 return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:dependencies=list(pool.map(inspect_resource,manifest['resources']))
for refs in dependencies:
 for resource in refs:
  dep=resource+'_c'
  if dep in owned:continue
  if dep.lower() in stock:external.add(dep)
  else:missing.add(dep)
assert not missing,missing
assert not any(p.endswith('.vnmskel_c') for p in owned)
assert len([p for p in owned if p.endswith('.vnmclip_c') and '+non_additive' not in p])==38
assert len([p for p in owned if '+non_additive.vnmclip_c' in p])==7
assert {p for p in owned if p.endswith('.vnmgraph_c')}=={r['override'] for r in plan['leaf_graphs']}
jump=next(r['override'] for r in plan['leaf_graphs'] if 'jump' in r['override'])
raw=subprocess.check_output([str(CLI),'-i',str(payload/jump),'-b','DATA'],encoding='utf-8');graph=parse_kv3(raw.split('--- Data for block "DATA" ---')[1]);paths=[]
for n in graph['m_nodes']:
 if n['_class']=='CNmClipNode::CDefinition' and graph['m_resources'][n['m_nDataSlotIdx']]==f'models/invoker_rem/{namespace}/double_jump.vnmclip':paths.append(graph['m_nodePaths'][n['m_nNodeIdx']])
assert len(paths)==1 and 'jump_air' in paths[0].lower(),paths
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
assert 'Success.' in (ROOT/f'reports/{prefix}_vpk_verify.log').read_text()
ik=json.loads((ROOT/f'reports/{tag}_compiled_ik_audit.json').read_text());assert ik['passed'];worst=max(v for c in ik['clips'] for v in c['maximum_compiled_goal_effector_error_m'].values())
report={'passed':True,'version':manifest['version'],'compiled_resources':len(owned),'clip_replacements':38,'additive_companion_clips':7,'leaf_graph_overrides':3,'sampling_skeleton_overrides':0,'missing_dependencies':[],'verified_stock_references':len(external),'second_jump_compiled_node':paths[0],'maximum_sampled_compiled_ik_follow_error_m':worst,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'zip_entries':1,'live_game_tested':False,'published':False}
(ROOT/f'reports/{prefix}_package_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
