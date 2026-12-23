"""Package the audited garment/neck hero over the complete Persona voice build."""
import hashlib,json,re,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry
plan=json.loads((ROOT/'config/runtime_v21_plan.json').read_text());PAYLOAD=ROOT/'staging/v21_compiled';BASE=ROOT/plan['base'];CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
audit=json.loads((ROOT/'reports/v21_content_audit.json').read_text());pose=json.loads((ROOT/'reports/v21_pose_skin_response.json').read_text());assert audit['passed'] and pose['passed']
owned={p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')};assert len(owned)==2094
model=plan['hero_model']+'_c';assert all((PAYLOAD/n).read_bytes()==(BASE/n).read_bytes() for n in owned if n!=model)
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))
raw=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/model)],encoding='utf8');refs=re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
missing=[r for r in refs if r+'_c' not in owned and (r+'_c').lower() not in stock];assert not missing,missing
assert not any('no_material' in r for r in refs)
vpk=ROOT/'dist'/('young_invoker_rem_'+plan['version']+'.vpk');resources=pack(PAYLOAD,vpk);assert vpk.read_bytes()==(ROOT/'reports/v21_review.vpk').read_bytes()
idx=entries(vpk);assert set(idx)==owned
for name in owned:assert read_entry(vpk,idx[name])==(PAYLOAD/name).read_bytes(),name
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v21_vpk_verify.log').write_text(verify)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
report={'passed':True,'version':plan['version'],'compiled_resources':len(owned),'changed_resources':[model],'unchanged_test20_resources':2093,
 'all_1938_rem_voices_and_35_helper_vocals_preserved':True,'content_audit':audit,'pose_skin_response':pose,'missing_dependencies':missing,
 'vpk_crc_hash_verified':True,'single_vpk_zip_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),
 'resources':resources,'live_game_tested':False,'native_cloth_executed_offline':False,'installed':False,'published':False}
(ROOT/'reports/v21_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ('resources','content_audit','pose_skin_response')},indent=2));print('PACKAGED',vpk.with_suffix('.zip'))
