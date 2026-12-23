"""Build a review folder and sound-only core VPK from installed Persona audio."""
import collections,csv,hashlib,html,json,struct,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import imageio_ffmpeg
from runtime_common import ROOT
from survey_persona_rem_voices import DOTA,REM,CLI,duration_v4
from audit_installed_animation import entries,read_entry
from package_dmm import pack

OUT=ROOT/'tests/voice_topic_test01';rows=json.loads((OUT/'mapping.json').read_text(encoding='utf8'));inv=json.loads((OUT/'inventory/voices.json').read_text(encoding='utf8'))
di=entries(DOTA);ri=entries(REM);payloads={'core':OUT/'replacements','adaptation':OUT/'optional_adaptations'}
assert len({r['target'] for r in rows})==len(rows)
for r in rows:
 assert r['target'].startswith('sounds/vo/familiar/') and r['target'] in ri
 assert r['source'].startswith('sounds/vo/invoker/') and r['source'] in di
 assert r['replacement_duration']<=r['original_duration']+.001 and r['persona_text']
 raw=read_entry(DOTA,di[r['source']]);assert abs(duration_v4(raw)-r['replacement_duration'])<1e-6
 # Voice samples must be standalone; RED2 build inputs are not runtime refs.
 _,_,_,offset,count=struct.unpack_from('<IHHII',raw)
 tags=[struct.unpack_from('<4s',raw,8+offset+12*i)[0] for i in range(count)]
 assert b'RERL' not in tags and len(raw)>struct.unpack_from('<I',raw)[0]
 r['sha256']=hashlib.sha256(raw).hexdigest()
 dest=payloads[r['tier']]/r['target'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
 for label,name,data in [('persona',Path(r['source']).name,raw),('rem',Path(r['target']).name,read_entry(REM,ri[r['target']]))]:
  dest=OUT/'reference_compiled'/label/name;dest.parent.mkdir(parents=True,exist_ok=True)
  if not dest.exists() or dest.read_bytes()!=data:dest.write_bytes(data)
 r['rem_audio']='audio/rem/'+Path(r['target']).name.removesuffix('.vsnd_c')+'.mp3'
 r['persona_audio']='audio/persona/'+Path(r['source']).name.removesuffix('.vsnd_c')+'.mp3'
for label in ('rem','persona'):
 log=OUT/f'inventory/decompile_{label}.log';dest=OUT/'audio'/label;dest.mkdir(parents=True,exist_ok=True)
 with log.open('w') as f:
  run=subprocess.run([str(CLI),'-i',str(OUT/'reference_compiled'/label),'-o',str(dest),'-d','--recursive','--threads','4'],stdout=f,stderr=subprocess.STDOUT)
 assert run.returncode==0,label
 print('EXPORTED listening audio',label,flush=True)
# Actual decode, not just extension/header checks. No normalized/re-encoded audio
# is substituted: compiled outputs retain the original Dota bytes.
audios=sorted({r[k] for r in rows for k in ('rem_audio','persona_audio')});ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
def decode(name):
 p=OUT/name;assert p.is_file(),name
 r=subprocess.run([ffmpeg,'-v','error','-nostdin','-i',str(p),'-f','null','-'],capture_output=True,text=True)
 assert r.returncode==0 and not r.stderr.strip(),(name,r.stderr)
 return name
with ThreadPoolExecutor(max_workers=4) as pool:decoded=list(pool.map(decode,audios))
print('DECODED',len(decoded),'audio previews',flush=True)

for tier,path in payloads.items():
 wanted={r['target'] for r in rows if r['tier']==tier}
 assert {p.relative_to(path).as_posix() for p in path.rglob('*') if p.is_file()}==wanted
core=[r for r in rows if r['tier']=='core']
vpk=OUT/'young_invoker_rem_voice-topic-test.1.vpk';resources=pack(payloads['core'],vpk,required_model=None)
idx=entries(vpk);assert set(idx)=={r['target'] for r in core}
model_test=ROOT/'dist/young_invoker_rem_0.1.0-runtime-test.18-book-dragon-helper.vpk'
assert model_test.is_file() and not set(idx)&set(entries(model_test))
for r in core:assert read_entry(vpk,idx[r['target']])==read_entry(DOTA,di[r['source']])
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify
(OUT/'inventory/vpk_verify.log').write_text(verify)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
(OUT/'mapping.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf8')
columns=['tier','topic','target','rem_text','source','persona_text','original_duration','replacement_duration','reason','events','response_groups','original_dialogue_available']
with (OUT/'mapping.csv').open('w',newline='',encoding='utf-8-sig') as f:
 writer=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore');writer.writeheader()
 for r in rows:writer.writerow(dict(r,events='; '.join(r['events']),response_groups='; '.join(r['response_groups'])))
unmatched=json.loads((OUT/'inventory/unmatched.json').read_text(encoding='utf8'))
with (OUT/'inventory/unmatched.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=['path','text','reason','candidate_topic'],extrasaction='ignore');w.writeheader();w.writerows(unmatched)

page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Persona → Rem voice topic test 1</title>
<style>body{font:16px system-ui;background:#17191f;color:#e8e8ee;margin:28px;max-width:1500px}h1{font-size:26px}p{max-width:1000px;color:#b9c0ce}input,select,button{font:inherit;padding:10px;background:#272c38;color:white;border:1px solid #515d73;border-radius:6px;margin:4px}input{width:360px}table{border-collapse:collapse;width:100%}td,th{padding:14px;text-align:left;vertical-align:top;border-bottom:1px solid #3b4150}th{color:#b1c6e9}td:nth-child(1){width:18%}td:nth-child(2),td:nth-child(3){width:30%}audio{width:100%;max-width:330px;margin-top:12px}small{display:block;color:#a8b2c3;overflow-wrap:anywhere;margin:6px 0}.tag{color:#d8b578}details{font-size:13px;color:#a8b2c3}a{color:#b8d3ff}</style>
<h1>Young Invoker → Rem: voice topic test 1</h1>
<p>Compare original Rem audio with Persona replacements. Core contains the stronger topic matches; optional adaptations include broader spell/identity changes. Neither set has been tested in game. Original speech timing is never exceeded; no speed, pitch or wording was edited.</p>
<p><a href="README.md">Folder guide</a> · <a href="mapping.csv">Mapping CSV</a> · <a href="inventory/rem_dialogue.csv">All Rem dialogue</a> · <a href="inventory/persona_dialogue.csv">All Persona dialogue</a> · <a href="inventory/unmatched.csv">Unchanged lines</a></p>
<label>Set <select id="tier"><option value="core">Core matches</option><option value="adaptation">Optional adaptations</option><option value="">Both sets</option></select></label>
<label>Topic <select id="topic"><option value="">All topics</option></select></label><input id="search" placeholder="Search either dialogue or filename" aria-label="Search dialogue"><button id="stop">Stop audio</button>
<p id="count"></p><table><thead><tr><th>Topic / match</th><th>Rem original</th><th>Young Invoker replacement</th><th>Reason</th></tr></thead><tbody id="rows"></tbody></table><p><button id="prev">Previous</button><span id="pageno"></span><button id="next">Next</button></p>
<script>const data=__ROWS__;let page=0;const $=id=>document.getElementById(id);const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
for(const t of [...new Set(data.map(r=>r.topic))].sort()){const o=document.createElement('option');o.value=t;o.textContent=t;$('topic').appendChild(o)}
function stop(){document.querySelectorAll('audio').forEach(a=>a.pause())}document.addEventListener('play',e=>{if(e.target.tagName==='AUDIO')document.querySelectorAll('audio').forEach(a=>{if(a!==e.target)a.pause()})},true);
function render(){stop();const q=$('search').value.toLowerCase();const matches=data.filter(r=>(!$('tier').value||r.tier===$('tier').value)&&(!$('topic').value||r.topic===$('topic').value)&&[r.target,r.source,r.rem_text,r.persona_text,r.reason].some(s=>s.toLowerCase().includes(q)));const max=Math.max(0,Math.ceil(matches.length/30)-1);page=Math.min(page,max);$('count').textContent=matches.length+' matches · core VPK includes core only · other hero voices and scene timing retained';$('rows').innerHTML=matches.slice(page*30,page*30+30).map(r=>`<tr><td>${esc(r.topic)}<small class="tag">${esc(r.tier)}</small>${r.original_dialogue_available?'':'<small>Original transcript unavailable; trigger/filename match.</small>'}</td><td>${esc(r.rem_text||'(No English dialogue supplied by game)')}<audio controls preload="none" src="${esc(r.rem_audio)}"></audio><small>${esc(r.target)}</small><small>${r.original_duration.toFixed(2)} s</small></td><td>${esc(r.persona_text)}<audio controls preload="none" src="${esc(r.persona_audio)}"></audio><small>${esc(r.source)}</small><small>${r.replacement_duration.toFixed(2)} s</small></td><td>${esc(r.reason)}<details><summary>Events / response groups</summary>${esc(r.events.join('; '))}<br>${esc(r.response_groups.join('; '))}</details></td></tr>`).join('');$('pageno').textContent=' Page '+(page+1)+' / '+(max+1)+' ';$('prev').disabled=page===0;$('next').disabled=page===max}
for(const id of ['tier','topic','search'])$(id).addEventListener('input',()=>{page=0;render()});$('stop').onclick=stop;$('prev').onclick=()=>{page--;render()};$('next').onclick=()=>{page++;render()};render();</script></html>'''
(OUT/'index.html').write_text(page.replace('__ROWS__',json.dumps(rows,ensure_ascii=False).replace('<','\\u003c')),encoding='utf8')
audit={'passed':True,'rem_inventory':len(inv['rem']),'persona_inventory':len(inv['persona']),'core_replacements':len(core),'optional_adaptations':len(rows)-len(core),'unmatched_unchanged':len(unmatched),
 'conversation_replies_in_core':sum(r['tier']=='core' and r['topic'].startswith('conversation /') for r in rows),'unique_persona_samples':len({r['source'] for r in rows}),
 'decoded_preview_count':len(decoded),'all_replacements_fit_original_duration':True,'standalone_v4_compiled_sounds':True,'compiled_audio_bytes_identical_to_installed_dota':True,
 'response_rules_soundevents_scene_timing_unchanged':True,'original_subtitles_unchanged':True,'vpk_crc_hash_verified':True,'single_vpk_zip_verified':True,'no_resource_overlap_with_model_test18':True,
 'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'resources':resources,'live_game_tested':False,'installed':False,'published':False}
(OUT/'audit.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in audit.items() if k!='resources'},indent=2));print('TEST FOLDER',OUT)
