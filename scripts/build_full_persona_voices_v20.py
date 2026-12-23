"""Full Rem VO coverage plus helper vocal effects, bundled with model test.18."""
import collections,csv,hashlib,json,re,shutil,struct,subprocess,wave,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import imageio_ffmpeg
from runtime_common import ROOT
from survey_persona_rem_voices import DOTA,REM,CLI,duration_v4
from audit_installed_animation import entries,read_entry
from package_dmm import pack

OUT=ROOT/'tests/voice_full_test20';PAYLOAD=ROOT/'staging/v20_full_persona_voices'
SDK=ROOT.parent/'tools/Reduced_CSDK_13';CONTENT=SDK/'content/citadel_addons/invoker_rem_voice20';GAME=SDK/'game/citadel_addons/invoker_rem_voice20'
MODEL=ROOT/'dist/young_invoker_rem_0.1.0-runtime-test.18-book-dragon-helper.vpk'
version='0.1.0-runtime-test.20-full-persona-voices';rows=json.loads((OUT/'mapping.json').read_text(encoding='utf8'))
di=entries(DOTA);ri=entries(REM);mi=entries(MODEL);ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
original_vo={n for n in ri if n.startswith('sounds/vo/familiar/') and n.endswith('.vsnd_c')}
assert len(rows)==1938 and {r['target'] for r in rows}==original_vo
for name,row in mi.items():
 p=PAYLOAD/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(read_entry(MODEL,row))
for row in rows:
 assert row['source'].startswith(('sounds/vo/invoker/kidvo_','sounds/vo/invoker/kidvoker_'))
 raw=read_entry(DOTA,di[row['source']]);assert row['replacement_duration']<=row['original_duration']+.001
 assert raw!=read_entry(REM,ri[row['target']])
 p=PAYLOAD/row['target'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
 p=OUT/'reference_persona'/Path(row['source']).name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
row_sources={r['source'] for r in rows}
grunt_sources=['sounds/vo/invoker/kidvoker_anger_04.vsnd_c','sounds/vo/invoker/kidvoker_anger_06.vsnd_c','sounds/vo/invoker/kidvoker_pain_03.vsnd_c']
for name in grunt_sources:
 p=OUT/'reference_persona'/Path(name).name;p.write_bytes(read_entry(DOTA,di[name]))
audio=OUT/'audio/persona';audio.mkdir(parents=True,exist_ok=True)
with (OUT/'source_audio_export.log').open('w') as f:
 result=subprocess.run([str(CLI),'-i',str(OUT/'reference_persona'),'-o',str(audio),'-d','--recursive','--threads','4'],stdout=f,stderr=subprocess.STDOUT)
assert result.returncode==0
print('EXPORTED',len(row_sources),'Persona recordings for full-bank review',flush=True)
def decode(path):
 run=subprocess.run([ffmpeg,'-v','error','-nostdin','-i',str(path),'-f','null','-'],capture_output=True,text=True)
 assert run.returncode==0 and not run.stderr.strip(),(str(path),run.stderr)
 return path
source_audio=[audio/(Path(n).name.removesuffix('.vsnd_c')+'.mp3') for n in row_sources|set(grunt_sources)]
with ThreadPoolExecutor(max_workers=4) as pool:decoded=list(pool.map(decode,source_audio))
print('DECODED',len(decoded),'unique source recordings',flush=True)
# Helper vocalizations are separate from spoken dialogue. Replace all 35 with
# short natural Persona grunts; trim silence and fade the end to fit each slot.
helper_names=sorted(n for n in ri if n.startswith('sounds/abilities/familiar/familiar_helper_emote') and n.endswith('.vsnd_c'))
assert len(helper_names)==35
for name in helper_names:
 p=OUT/'reference_helper'/Path(name).name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(read_entry(REM,ri[name]))
helper_audio=OUT/'audio/original_helper';helper_audio.mkdir(parents=True,exist_ok=True)
with (OUT/'helper_audio_export.log').open('w') as f:
 result=subprocess.run([str(CLI),'-i',str(OUT/'reference_helper'),'-o',str(helper_audio),'-d','--recursive','--threads','4'],stdout=f,stderr=subprocess.STDOUT)
assert result.returncode==0
compact=[]
for i,name in enumerate(grunt_sources):
 p=OUT/f'audio/persona_grunt_{i}.wav'
 subprocess.run([ffmpeg,'-v','error','-y','-i',str(audio/(Path(name).name.removesuffix('.vsnd_c')+'.mp3')),'-af','silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_threshold=-45dB','-ac','1','-ar','44100',str(p)],check=True)
 with wave.open(str(p)) as w:duration=w.getnframes()/w.getframerate()
 compact.append((duration,p,name))
helper_rows=[];helper_preview=OUT/'audio/helper_replacements';helper_preview.mkdir(parents=True,exist_ok=True)
for i,name in enumerate(helper_names):
 stem=Path(name).name.removesuffix('.vsnd_c');original=read_entry(REM,ri[name]);vsnd_source=helper_audio/(stem+'.vsnd')
 duration=float(re.search(r'm_flDuration\s*=\s*([\d.]+)',vsnd_source.read_text(encoding='utf8')).group(1)) if vsnd_source.exists() else duration_v4(original)
 eligible=[r for r in compact if r[0]<=duration]
 selected=(eligible or sorted(compact))[i%len(eligible or compact)]
 source_duration,source,source_name=selected;length=min(source_duration,duration);wav=CONTENT/name.removesuffix('.vsnd_c');wav=wav.with_suffix('.wav');wav.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run([ffmpeg,'-v','error','-y','-i',str(source),'-t',str(length),'-af',f'afade=t=in:d=0.008,afade=t=out:st={max(0,length-.012)}:d=0.012','-ac','1','-ar','44100',str(wav)],check=True)
 log=OUT/f'compile_helper_{i:02d}.log'
 with log.open('w') as f:run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(wav),'-game',str(SDK/'game/citadel'),'-nop4','-f'],stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace');assert run.returncode==0 and '0 failed' in text and 'RESOURCE COMPILE ERROR' not in text,(name,str(log))
 output=GAME/name;assert output.is_file(),output
 target=PAYLOAD/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(output,target);shutil.copy2(wav,helper_preview/(stem+'.wav'))
 helper_rows.append({'target':name,'source':source_name,'source_processing':'Trim boundary silence; short fade; crop only when necessary to fit original helper slot; no pitch/speed changes.',
  'original_duration':duration,'replacement_duration':length,'source_voice':'Young Invoker Persona','compiled_bytes':output.stat().st_size})
 if (i+1)%10==0:print('COMPILED',i+1,'/ 35 helper vocalizations',flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(decode,sorted(helper_preview.glob('*.wav'))))
(OUT/'helper_mapping.json').write_text(json.dumps(helper_rows,indent=2))
all_expected=set(mi)|original_vo|set(helper_names);assert len(all_expected)==2094
assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()}==all_expected
for r in helper_rows:assert r['replacement_duration']<=r['original_duration']+.001
for name in helper_names:assert (PAYLOAD/name).read_bytes()!=read_entry(REM,ri[name])
# The current event script names only sounds under this full override bank.
from runtime_common import parse_kv3
events=parse_kv3((ROOT/'tests/voice_topic_test01/inventory/rem_soundevents.kv3').read_text())
references=set()
for e in events.values():
 if not isinstance(e,dict):continue
 refs=e.get('vsnd_files',[]);refs=[refs] if isinstance(refs,str) else refs;references.update(n+'_c' for n in refs)
assert references<=original_vo,sorted(references-original_vo)
vpk=ROOT/'dist'/('young_invoker_rem_'+version+'.vpk');resources=pack(PAYLOAD,vpk);idx=entries(vpk);assert set(idx)==all_expected
for name in all_expected:assert read_entry(vpk,idx[name])==(PAYLOAD/name).read_bytes(),name
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify
(ROOT/'reports/v20_vpk_verify.log').write_text(verify)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
for name,row in mi.items():assert read_entry(vpk,idx[name])==read_entry(MODEL,row)
audit={'passed':True,'version':version,'rem_voice_bank_resources':len(original_vo),'rem_voice_bank_replaced':len(rows),'unreplaced_rem_voice_bank_resources':0,
 'helper_vocalizations_replaced':len(helper_rows),'source_persona_recordings_used':len(row_sources),'unique_source_audio_decodes':len(decoded),'helper_preview_decodes':len(helper_rows),
 'all_generated_rem_voice_event_paths_covered':True,'all_original_selection_variants_replaced':True,'all_ability_and_asleep_variants_replaced':True,
 'all_replacements_fit_original_duration':True,'model_test18_all_121_resources_byte_identical':True,'hero_dialogue_audio_is_only_installed_persona_samples':True,
 'compiled_resources':len(all_expected),'optional_broad_adaptations_now_enabled':True,'source_mapping':'tests/voice_full_test20/mapping.json',
 'tactical_named_and_location_details_may_be_lost':True,'old_in_game_subtitle_words_retained':True,'vpk_crc_hash_verified':True,'single_vpk_zip_verified':True,
 'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'resources':resources,'live_game_tested':False,'installed':False,'published':False}
(ROOT/'reports/v20_package_audit.json').write_text(json.dumps(audit,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(audit,indent=2));(OUT/'audit.json').write_text(json.dumps({k:v for k,v in audit.items() if k!='resources'},indent=2))
print(json.dumps({k:v for k,v in audit.items() if k!='resources'},indent=2));print('PACKAGED',vpk.with_suffix('.zip'))
