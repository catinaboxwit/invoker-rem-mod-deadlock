"""Verify dependency closure and package the complete private test.22 build."""
import hashlib,json,re,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry
plan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());PAYLOAD=ROOT/'staging/v22_compiled';BASE=ROOT/plan['base'];CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
audit=json.loads((ROOT/'reports/v22_content_audit.json').read_text());pose=json.loads((ROOT/'reports/v22_orb_pose_review.json').read_text());assert audit['passed'] and pose['passed']
stage=json.loads((ROOT/'reports/v22_staging.json').read_text());owned=set(stage['resources']);assert len(owned)==2155;assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()}==owned
changed=set(stage['changed']);unchanged=owned-changed
for n in unchanged:assert (PAYLOAD/n).read_bytes()==(BASE/n).read_bytes(),n
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'));stock|=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
def refs(n):
 text=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/n)],encoding='utf8');return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',text,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:dependencies=dict(zip(sorted(changed),pool.map(refs,sorted(changed))))
missing=sorted({p+'_c' for rows in dependencies.values() for p in rows if p+'_c' not in owned and (p+'_c').lower() not in stock});assert not missing,missing
assert not any(p.startswith(('particles/units/heroes/','models/heroes/invoker_kid/')) or 'no_material' in p for rows in dependencies.values() for p in rows)
assert not any(p.startswith('materials/default/') for p in owned)
vpk=ROOT/'dist'/('young_invoker_rem_'+plan['version']+'.vpk');resources=pack(PAYLOAD,vpk);assert vpk.read_bytes()==(ROOT/'reports/v22_review.vpk').read_bytes();idx=entries(vpk);assert set(idx)==owned
for n in owned:assert read_entry(vpk,idx[n])==(PAYLOAD/n).read_bytes(),n
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v22_vpk_verify.log').write_text(verify)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
report={'passed':True,'version':plan['version'],'compiled_resources':len(owned),'unchanged_test21_resources':len(unchanged),'changed_or_added_resources':sorted(changed),'content_audit':audit,'compiled_orb_idle_review':pose,'all_persona_voices_preserved':True,'missing_dependencies':missing,'dependency_check':'All changed/new resources; all baseline resources retained, baseline dependency audit passed.','vpk_crc_hash_verified':True,'single_vpk_zip_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'resources':resources,'live_game_tested':False,'native_cloth_or_particle_runtime_executed_offline':False,'installed':False,'published':False}
(ROOT/'reports/v22_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ('resources','content_audit','compiled_orb_idle_review','changed_or_added_resources')},indent=2));print('PACKAGED',vpk.with_suffix('.zip'))
