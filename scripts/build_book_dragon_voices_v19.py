"""Bundle the verified test.18 model and core voice test into one DMM import."""
import hashlib,json,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
from package_dmm import pack

MODEL=ROOT/'dist/young_invoker_rem_0.1.0-runtime-test.18-book-dragon-helper.vpk'
VOICE=ROOT/'tests/voice_topic_test01/young_invoker_rem_voice-topic-test.1.vpk'
PAYLOAD=ROOT/'staging/v19_book_dragon_voices';CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
version='0.1.0-runtime-test.19-book-dragon-voices'
model_audit=json.loads((ROOT/'reports/v18_package_audit.json').read_text())
voice_audit=json.loads((ROOT/'tests/voice_topic_test01/audit.json').read_text())
assert model_audit['passed'] and voice_audit['passed']
assert hashlib.sha256(MODEL.read_bytes()).hexdigest()==model_audit['vpk_sha256']
assert hashlib.sha256(VOICE.read_bytes()).hexdigest()==voice_audit['vpk_sha256']
mi=entries(MODEL);vi=entries(VOICE)
assert len(mi)==121 and len(vi)==134 and not set(mi)&set(vi)
assert all(n.startswith('sounds/vo/familiar/') and n.endswith('.vsnd_c') for n in vi)
for source,index in ((MODEL,mi),(VOICE,vi)):
 for name,row in index.items():
  target=PAYLOAD/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(read_entry(source,row))
assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()}==set(mi)|set(vi)
vpk=ROOT/'dist'/('young_invoker_rem_'+version+'.vpk');resources=pack(PAYLOAD,vpk)
out=entries(vpk);assert set(out)==set(mi)|set(vi)
for source,index in ((MODEL,mi),(VOICE,vi)):
 for name,row in index.items():assert read_entry(vpk,out[name])==read_entry(source,row),name
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify
(ROOT/'reports/v19_vpk_verify.log').write_text(verify)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
report={'passed':True,'version':version,'model_resources':len(mi),'voice_resources':len(vi),'compiled_resources':len(out),
 'model_test18_all_bytes_preserved':True,'voice_test01_all_bytes_preserved':True,'voice_and_model_paths_disjoint':True,
 'single_vpk_zip_verified':True,'vpk_crc_hash_verified':True,'partial_voice_replacement':True,'optional_voice_adaptations_included':False,
 'diagnosis':'Enabled addons contained only model test.18 and zero Rem voice replacement resources; standalone voice test was not installed.',
 'installed_audit':'reports/voice_test01_installed_audit.json','sources':{'model':str(MODEL),'voice':str(VOICE)},
 'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'resources':resources,'live_game_tested':False,'installed':False,'published':False}
(ROOT/'reports/v19_package_audit.json').write_text(json.dumps(report,indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='resources'},indent=2));print('PACKAGED',vpk.with_suffix('.zip'))
