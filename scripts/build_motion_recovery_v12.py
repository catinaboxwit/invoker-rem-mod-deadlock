"""Restore user-observed test.8 A body motion while retaining the test.11 helper orbit."""
import ast,hashlib,json,re,shutil,struct,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from package_dmm import pack
from runtime_common import ROOT

CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
BASE=ROOT/'staging/diagnostics/stock-motion'
ORBIT=ROOT/'staging/v11_compiled'
PAYLOAD=ROOT/'staging/v12_compiled'
VERSION='0.1.0-runtime-test.12-stock-motion-orbit'
MODEL='models/heroes_wip/familiar/familiar_wip.vmdl_c'
manifest=json.loads((ROOT/'dist/young_invoker_rem_0.1.0-runtime-test.11.manifest.json').read_text())
replacements=set(manifest['changed_existing_resources'])|set(manifest['new_resources'])
assert replacements=={'models/abilities/familiar/familiar_helper_npc.vmdl_c','particles/abilities/familiar/familiar_sprite_ambient.vpcf_c'}|{
    f'models/invoker_rem/orbit/orb_{n}.vmdl_c' for n in ('quas','wex','exort')}|{
    f'particles/invoker_rem/orbit_{n}.vpcf_c' for n in ('quas','wex','exort')}
owned={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')}|replacements
assert not any(p.endswith(('.vnmclip_c','.vnmgraph_c','.vnmskel_c')) for p in owned)
if PAYLOAD.exists():assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')}<=owned
for name in owned:
    source=(ORBIT if name in replacements else BASE)/name
    destination=PAYLOAD/name;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,destination)
for name in owned-replacements:assert (PAYLOAD/name).read_bytes()==(BASE/name).read_bytes()
assert (PAYLOAD/MODEL).read_bytes()==(BASE/MODEL).read_bytes()
assert (PAYLOAD/MODEL).read_bytes()==(ORBIT/MODEL).read_bytes()

tree=ast.parse((ROOT/'scripts/stage_compiled_candidate.py').read_text())
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='base_resources')
scope={'LIVE':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),'struct':struct}
exec(compile(ast.Module(body=[fn],type_ignores=[]),'index','exec'),scope)
stock=scope['base_resources']()
def refs(name):
    raw=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/name)],encoding='utf-8')
    return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:deps=list(pool.map(refs,sorted(owned)))
missing={d+'_c' for row in deps for d in row if d+'_c' not in owned and (d+'_c').lower() not in stock}
assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+VERSION+'.vpk')
resources=pack(PAYLOAD,vpk)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8')
assert 'Success.' in verify
(ROOT/'reports/v12_vpk_verify.log').write_text(verify)
old={r['path'] for r in manifest['resources']}
removed=sorted(old-owned)
assert len(removed)==48 and all(p.endswith(('.vnmclip_c','.vnmgraph_c')) for p in removed)
report={'version':VERSION,'passed':True,'resources':resources,'removed_custom_animation_resources':removed,
        'custom_clip_graph_skeleton_count':0,'hero_model_byte_identical_to_test8_A_and_test11':True,
        'base':'User observed test.8 A: legs move and jump is reasonable; upper-body stiffness was still reported.',
        'all_other_base_resources_byte_identical':True,'test11_orbit_resources_preserved':True,
        'missing_dependencies':[],'live_game_tested':False,'installed':False,'published':False,
        'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),
        'limitations':'Recovery/isolation build. Persona custom idle/run/ranged/double-jump clips are disabled. Does not claim to fix the custom animation runtime cause or earlier upper-body stiffness.'}
vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
(ROOT/'reports/v12_motion_recovery_audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ('resources','removed_custom_animation_resources')},indent=2))
print('PACKAGED',vpk.with_suffix('.zip'),len(resources),'resources; removed',len(removed),'custom animation resources')
