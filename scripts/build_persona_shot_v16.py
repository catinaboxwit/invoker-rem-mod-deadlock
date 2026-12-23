"""Package the verified two-times body mass and additive Persona firing trial."""
import ast,hashlib,json,math,re,struct,subprocess,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from runtime_common import ROOT
from audit_v13_mesh import load
from package_dmm import pack
plan=json.loads((ROOT/'config/runtime_v16_plan.json').read_text())
compile_audit=json.loads((ROOT/'reports/v16_compile_audit.json').read_text())
shot_audit=json.loads((ROOT/'reports/v16_compiled_shot_audit.json').read_text())
assert compile_audit['passed'] and shot_audit['passed']
PAYLOAD=ROOT/'staging/v16_compiled';BASE=ROOT/'staging/v15_compiled'
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe';MODEL='models/heroes_wip/familiar/familiar_wip.vmdl_c'
resources={p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')}
old_resources={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')}
assert resources-old_resources=={plan['clip_override']+'_c','models/heroes_wip/familiar/clips/shoot_idle.vnmclip+non_additive.vnmclip_c'}
for n in old_resources-{MODEL}:assert (BASE/n).read_bytes()==(PAYLOAD/n).read_bytes(),n
assert len(resources)==75 and not any(n.endswith('.vnmskel_c') for n in resources)

old=load('v15_native_stability.gltf');new=load('v16_persona_shot.gltf')
assert len(old)==len(new)==6
position_error=weight_error=0.
for a,b in zip(old,new):
 assert len(a['positions'])==len(b['positions']) and a['indices']==b['indices']
 position_error=max(position_error,max(math.dist(x,y) for x,y in zip(a['positions'],b['positions'])))
 for x,y in zip(a['skin'],b['skin']):weight_error=max(weight_error,max(abs(x.get(n,0)-y.get(n,0)) for n in set(x)|set(y)))
assert position_error<1e-5 and weight_error<1e-6,(position_error,weight_error)

tree=ast.parse((ROOT/'scripts/stage_compiled_candidate.py').read_text())
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='base_resources')
scope={'LIVE':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),'struct':struct}
exec(compile(ast.Module(body=[fn],type_ignores=[]),'index','exec'),scope);stock=scope['base_resources']()
def refs(name):
 raw=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/name)],encoding='utf8')
 return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:dependencies=list(pool.map(refs,sorted(resources)))
missing={d+'_c' for row in dependencies for d in row if d+'_c' not in resources and (d+'_c').lower() not in stock}
assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+plan['version']+'.vpk');manifest=pack(PAYLOAD,vpk)
# The motion audit was performed on exactly these packed bytes, avoiding VRF's
# preference for stock VPK resources over a loose review search folder.
assert vpk.read_bytes()==(ROOT/'reports/v16_review.vpk').read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify
(ROOT/'reports/v16_vpk_verify.log').write_text(verify)
report={'passed':True,'version':plan['version'],'resources':manifest,
 'compiled_mass_audit':compile_audit,'compiled_shot_audit':shot_audit,
 'mesh_audit':{'vertices':sum(len(p['positions']) for p in new),'primitives':6,'triangles_identical':True,
               'maximum_position_difference_m':position_error,'maximum_skin_weight_difference':weight_error},
 'missing_dependencies':[],'other_72_resources_unchanged':True,
 'stock_sampling_skeleton_not_packaged':True,'new_graph_overrides':0,
 'physics_executed_offline':False,'live_game_tested':False,'published':False,
 'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest()}
(ROOT/'reports/v16_package_audit.json').write_text(json.dumps(report,indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ('resources','compiled_mass_audit','compiled_shot_audit')},indent=2))
print('PACKAGED',vpk.with_suffix('.zip'))
