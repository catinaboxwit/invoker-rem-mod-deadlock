"""Audit a one-file removal and pack the exact cosmetic payload for DMM."""
import hashlib,json,re,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry
p=json.loads((ROOT/'config/runtime_v43_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];before={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert before-owned==set(p['removed_resources']) and not owned-before
for name in owned:assert (payload/name).read_bytes()==(base/name).read_bytes(),name
assert (base/'scripts/abilities.vdata_c').read_bytes()==(ROOT/'staging/v31_compiled/scripts/abilities.vdata_c').read_bytes();old_audio=json.loads((ROOT/'reports/v31_content_audit.json').read_text());assert old_audio['passed'] and old_audio['independent_reader_all_other_ability_values_and_annotations_identical'];fields=old_audio['ability_fields_changed'];assert len(fields)==3
source=ROOT/'assets/v43_reference/dmm_v2.3.0/packages/hero-parser/src/detect-hero.ts';rust=ROOT/'assets/v43_reference/dmm_v2.3.0/packages/hero-parser/src-rs/lib.rs';ts=source.read_text();rs=rust.read_text();ts_paths=set(re.findall(r'"(scripts/[^"\n]+\.vdata_c)"',ts));rs_paths=set(re.findall(r'"(scripts/[^"\n]+\.vdata_c)"',rs.split('fn extract_internal_name')[0]));assert ts_paths==rs_paths=={'scripts/abilities.vdata_c','scripts/heroes.vdata_c','scripts/generic_data.vdata_c'}
critical_before=sorted(before&ts_paths);critical_after=sorted(owned&ts_paths);assert critical_before==p['removed_resources'] and not critical_after
# Inspect the real packed VPK tree, not only the staging directory.
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);idx=entries(vpk);assert set(idx)==owned
for name in owned:assert read_entry(vpk,idx[name])==(payload/name).read_bytes()
input_path=ROOT/'reports/v43_dmm_predicate_inputs.json';input_path.write_text(json.dumps({'test42':sorted(before),'test43_packed':sorted(idx)}));resultpath=ROOT/'reports/v43_dmm_critical_check.json';run=subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(input_path),str(resultpath)],check=True,capture_output=True,text=True);detector=json.loads(resultpath.read_text());assert detector['test42']['criticalPaths']==p['removed_resources'] and detector['test43_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
# The unchanged resources retain their complete dependency closure against the
# current game and the cosmetic payload. VPK resource refs are read directly.
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
def refs(blob):
 assert len(blob)>=16
 _,header,version,offset,count=struct.unpack_from('<IHHII',blob);assert header==12 and count<1000
 out=[]
 for i in range(count):
  at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',blob,at)
  if tag!=b'RERL':continue
  start=at+4+rel;raw=blob[start:start+size];off,n=struct.unpack_from('<II',raw)
  for j in range(n):
   pos=off+j*16;_,relative=struct.unpack_from('<QI',raw,pos);begin=pos+8+relative;end=raw.index(0,begin);out.append(raw[begin:end].decode())
 return out
allrefs={name:refs((payload/name).read_bytes()) for name in sorted(owned)};missing=sorted({r+'_c' for rows in allrefs.values() for r in rows if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing,missing
cli=ROOT/'tools/cli/Source2Viewer-CLI.exe';verify=subprocess.check_output([str(cli),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v43_vpk_verify.log').write_text(verify)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
report={'passed':True,'version':p['version'],'compiled_resources':len(owned),'test42_resources':len(before),'removed_resources':p['removed_resources'],'changed_or_added_resources':[],'byte_identical_test42_resources':len(owned),'dmm_2_3_0_production_critical_predicate':detector,'critical_paths_after':critical_after,'ability_override_previously_only_changed_three_audio_routes':fields,'all_model_animation_cloth_neck_orb_book_fx_voice_fire_audio_and_other_resource_bytes_preserved':True,'missing_dependencies':missing,'full_payload_resource_reference_scan':True,'vpk_crc_hash_and_zip_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'resources':resources,'live_game_tested':False,'dmm_gui_import_tested':False,'installed':False,'published':False}
(ROOT/'reports/v43_package_audit.json').write_text(json.dumps(report,indent=2));(ROOT/'reports/v43_content_audit.json').write_text(json.dumps({k:v for k,v in report.items() if k!='resources'},indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',vpk.with_suffix('.zip'));print('DMM CRITICAL PATHS',critical_after);print('IDENTICAL ASSETS',len(owned),'REMOVED',p['removed_resources']);print('VPK SHA256',report['vpk_sha256'])
