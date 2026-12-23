"""Test.31: no muzzle flash, orb-centered launch and spell-only fire/hits."""
import json,shutil,re,subprocess,wave
from pathlib import Path
import numpy as np
import imageio_ffmpeg
from runtime_common import ROOT,parse_kv3,serialize,save,walk
from audit_installed_animation import entries,read_entry
from patch_kv3_v5_fields import patch_fields
prior=json.loads((ROOT/'config/runtime_v30_plan.json').read_text());p=json.loads(json.dumps(prior));p['version']='0.1.0-runtime-test.31-orb-shot-audio';p['base']='staging/v30_compiled'
for k in ('content','game'):
 p[k]=p[k].replace('invoker_rem_book30','invoker_rem_book31');shutil.copytree(prior[k],p[k],dirs_exist_ok=True)
def write(path,d,header):
 text=serialize(d);text=re.sub(r'"((?:particles|materials)/[^"\n]+\.(?:vpcf|vtex))"',r'resource:"\1"',text);text=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',text);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(header+'\n'+text+'\n')
content=Path(p['content']);game=Path(p['game']);hero=content/p['hero_model'];text=hero.read_text();doc=parse_kv3(text);attach=[n for n in walk(doc) if n.get('_class')=='Attachment'];orb=next(n for n in attach if n['name']=='iv_orb_cluster22');muzzle=next(n for n in attach if n['name']=='muzzle_fx');before=dict(muzzle)
for k in ('parent_bone','relative_origin','relative_angles','ignore_rotation','weight'):muzzle[k]=orb[k]
write(hero,doc,text.splitlines()[0]);fx='particles/weapon_fx/familiar/familiar_muzzle_flash.vpcf';text=(content/fx).read_text();d=parse_kv3(text)
for k in ('m_Children','m_Renderers','m_Emitters','m_Initializers','m_Operators'):d[k]=[]
d['m_nMaxParticles']=0;write(content/fx,d,text.splitlines()[0]);glow='particles/invoker_rem/quas_attack/quas_glow.vpcf';text=(content/glow).read_text();d=parse_kv3(text);d['m_nInitialParticles']=1;d['m_Emitters'].append({'_class':'C_OP_InstantaneousEmitter','m_nParticlesToEmit':{'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':1.},'m_flStartTime':0.});write(content/glow,d,text.splitlines()[0]);p['particle_sources']=[fx,glow]
# Increase the existing PCM amplitude exactly 1.3x without changing event mixing.
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();mapping=[]
for target in prior['audio_targets']:
 wav=target.replace('.vsnd_c','.wav');source=Path(prior['content'])/wav;dest=content/wav
 r=subprocess.run([ffmpeg,'-v','error','-y','-i',str(source),'-af','volume=1.3','-c:a','pcm_s16le',str(dest)],capture_output=True);assert r.returncode==0,r.stderr;mapping.append({'target':target,'wav':wav,'gain_relative_test30':1.3,'source_wav':str(source)})
dota=Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk');idx=entries(dota);source='sounds/weapons/hero/witch_doctor/projectile_impact.vsnd_c';ref=ROOT/'assets/v31_reference'/source;ref.parent.mkdir(parents=True,exist_ok=True);ref.write_bytes(read_entry(dota,idx[source]));decoded=ROOT/'assets/v31_reference/projectile_impact.wav';r=subprocess.run([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(ref),'-d','-o',str(decoded)],capture_output=True);assert r.returncode==0
impact='sounds/invoker_rem/projectile31/invoker_projectile_impact.wav';dest=content/impact;dest.parent.mkdir(parents=True,exist_ok=True);r=subprocess.run([ffmpeg,'-v','error','-y','-i',str(decoded),'-af','volume=0.5','-ar','44100','-ac','1','-c:a','pcm_s16le',str(dest)],capture_output=True);assert r.returncode==0;mapping.append({'target':impact.replace('.wav','.vsnd_c'),'wav':impact,'source_event':'Hero_Invoker.ProjectileImpact','source_resource':source,'source_event_gain':.5})
silent='sounds/invoker_rem/projectile31/silent_whiz.wav';dest=content/silent
with wave.open(str(dest),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(44100);w.writeframes(bytes(8820))
mapping.append({'target':silent.replace('.wav','.vsnd_c'),'wav':silent,'silence':True});p['audio_targets']=[r['target'] for r in mapping];p['audio_sources']=[r['wav'] for r in mapping]
bankpath=content/'soundevents/hero/familiar.vsndevts';bank=parse_kv3(bankpath.read_text());fire=bank['Familiar.Wpn.Fire'];fire['base']='Base.Ability.Detached.Close'
for k in ('vsnd_files_tail','vsnd_files_tail_interior','vsnd_files_last_shot'):fire[k]=[]
fire['tail_vol_offset_db']=-120.;fire['tail_interior_vol_offset_db']=-120.
impact_event={'base':'Base.Ability.Detached.Close','volume':-6.,'vsnd_files':[impact.replace('.wav','.vsnd')]}
bank['Familiar.Wpn.Impact']=dict(impact_event);bank['Familiar.Wpn.HeroImpact']=dict(impact_event);bank['Familiar.Wpn.HeroImpact.Heavy']=dict(impact_event);bank['Familiar.Wpn.Whiz']={'base':'Base.Ability.Detached.Close','volume':-120.,'vsnd_files':[silent.replace('.wav','.vsnd')]};save(bankpath,bank)
ability='scripts/abilities.vdata_c';root=('ability_familiar_primary_weapon_bubblegun','m_mapWeaponInfos','primary');replacements={root+(k,):v for k,v in [('m_strLocalPlayerBulletImpactSound','Familiar.Wpn.HeroImpact'),('m_strLocalPlayerBulletImpactHeavySound','Familiar.Wpn.HeroImpact.Heavy'),('m_strBulletWhizSound','Familiar.Wpn.Whiz')]};native=(ROOT/'assets/v31_reference'/ability).read_bytes();patched,patch_report=patch_fields(native,replacements);out=game/ability;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(patched);p['native_patches']=[ability]
(ROOT/'config/runtime_v31_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v31_projectile_audio.json').write_text(json.dumps({'muzzle_before':before,'muzzle_after':muzzle,'orb_cluster_attachment':orb,'firing_flash_removed':True,'instant_projectile_seed_at_tracker_cp3':True,'firing_pcm_amplitude_multiplier':1.3,'fire_event_no_longer_inherits_pistol_graph':True,'impact_source':'Hero_Invoker.ProjectileImpact','audio_mapping':mapping,'native_ability_patch':patch_report},indent=2));print('PREPARED no flash; orb-centered launch; 1.3x fire audio; Invoker hit SFX; scoped native hit/whiz routing',flush=True)
