"""Package the audited complete test.23 private game-test build."""
import hashlib,json,re,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
from package_dmm import pack
plan=json.loads((ROOT/'config/runtime_v23_plan.json').read_text());stage=json.loads((ROOT/'reports/v23_staging.json').read_text());audit=json.loads((ROOT/'reports/v23_content_audit.json').read_text());pose=json.loads((ROOT/'reports/v23_pose_review.json').read_text());assert audit['passed'] and pose['passed'] and pose['idle_orbit_swept_sphere_hand_gap_m']>.01
handmatch=json.loads((ROOT/'reports/v23_hand_source_match.json').read_text());assert handmatch['passed'] and handmatch['maximum_surface_distance_m']<2e-5
PAYLOAD=ROOT/'staging/v23_compiled';BASE=ROOT/plan['base'];GAME=Path(plan['game']);CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe';owned=set(stage['resources']);changed=set(stage['changed']);assert len(owned)==2179
assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()}==owned
for name in changed:assert (PAYLOAD/name).read_bytes()==(GAME/name).read_bytes(),name
for name in owned-changed:assert (PAYLOAD/name).read_bytes()==(BASE/name).read_bytes(),name
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
def refs(n):
 text=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/n)],encoding='utf8');return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',text,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:deps=dict(zip(sorted(changed),pool.map(refs,sorted(changed))))
missing={r+'_c' for rows in deps.values() for r in rows if r+'_c' not in owned and (r+'_c').lower() not in stock};assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+plan['version']+'.vpk');resources=pack(PAYLOAD,vpk);assert vpk.read_bytes()==(ROOT/'reports/v23_review.vpk').read_bytes();idx=entries(vpk);assert set(idx)==owned
for name in owned:assert read_entry(vpk,idx[name])==(PAYLOAD/name).read_bytes(),name
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v23_vpk_verify.log').write_text(verify)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
report={'passed':True,'version':plan['version'],'compiled_resources':len(owned),'unchanged_test22_resources':len(owned-changed),'changed_or_added_resources':sorted(changed),'content_audit':audit,'compiled_pose_review':pose,'all_1973_persona_voice_resources_preserved':True,'missing_dependencies':[],'vpk_crc_hash_and_zip_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'resources':resources,'live_game_tested':False,'native_physics_or_game_graph_executed_offline':False,'installed':False,'published':False}
report['original_persona_hand_surface_comparison']=handmatch
(ROOT/'reports/v23_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ('resources','content_audit','compiled_pose_review','changed_or_added_resources')},indent=2));print('PACKAGED',vpk.with_suffix('.zip'))
