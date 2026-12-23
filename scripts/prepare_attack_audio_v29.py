"""Make three subtle variants of the actual Invoker attack event sample."""
import json,subprocess,shutil,wave
from pathlib import Path
from runtime_common import ROOT,parse_kv3,save
from audit_installed_animation import entries,read_entry
import imageio_ffmpeg
p=json.loads((ROOT/'config/runtime_v29_plan.json').read_text());vpk=Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk');idx=entries(vpk);name='sounds/weapons/hero/witch_doctor/attack.vsnd_c';out=ROOT/'assets/v29_reference'/name;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(read_entry(vpk,idx[name]));decoded=ROOT/'assets/v29_reference/decoded';decoded.mkdir(exist_ok=True)
result=subprocess.run([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(out),'-d','-o',str(decoded/'attack.wav')],capture_output=True,text=True);assert result.returncode==0,result.stdout+result.stderr
files=[f for f in decoded.rglob('*') if f.suffix.lower() in ('.wav','.mp3')];assert len(files)==1,files;original=files[0];ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();sources=[]
for i,pitch in enumerate((.96,1.,1.04)):
 wav=ROOT/f'assets/v29_reference/attack_variant_{i+1}.wav';r=subprocess.run([ffmpeg,'-y','-i',str(original),'-af',f'asetrate=44100*{pitch},aresample=44100,volume=0.55,afade=t=in:d=0.003','-ar','44100','-ac','1','-c:a','pcm_s16le',str(wav)],capture_output=True,text=True);assert r.returncode==0,r.stderr
 with wave.open(str(wav)) as w:duration=w.getnframes()/w.getframerate()
 sources.append({'file':str(wav),'pitch_multiplier':pitch,'duration':duration})
mapping=[]
for i,target in enumerate(p['audio_targets']):
 source=sources[i%3];dest=Path(p['content'])/target.replace('.vsnd_c','.wav');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source['file'],dest);mapping.append({'target':target,'wav':dest.relative_to(p['content']).as_posix(),'variant':i%3+1,**source})
(ROOT/'config/v29_attack_audio.json').write_text(json.dumps({'original_event':'Hero_Invoker.Attack','original_resource':name,'persona_has_no_attack_sound_override_in_items_game':True,'distinct_original_attack_recordings':1,'three_pitch_variants_not_three_original_recordings':True,'gain':.55,'original_weapon_random_selection_preserved':True,'last_shot_replaced':True,'mapping':mapping},indent=2));print('PREPARED 3 pitch variants across',len(mapping),'native fire/last-shot slots')
bank=parse_kv3((ROOT/'assets/v29_reference/familiar.vsndevts').read_text());bank['Familiar.Wpn.Fire']['tail_vol_offset_db']=-120.;bank['Familiar.Wpn.Fire']['tail_interior_vol_offset_db']=-120.;save(Path(p['content'])/'soundevents/hero/familiar.vsndevts',bank);p['soundevents']=['soundevents/hero/familiar.vsndevts'];(ROOT/'config/runtime_v29_plan.json').write_text(json.dumps(p,indent=2))
