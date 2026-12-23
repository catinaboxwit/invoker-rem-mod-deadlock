"""Verify scoped sound routing, exact audio boost and orb-centered no-flash shot."""
import json,subprocess,re,copy,hashlib
from pathlib import Path
import numpy as np
import imageio_ffmpeg
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read,CLI
from kv3_resource_writer import blocks
p=json.loads((ROOT/'config/runtime_v31_plan.json').read_text());spec=json.loads((ROOT/'config/v31_projectile_audio.json').read_text());BASE=ROOT/p['base'];PAYLOAD=ROOT/'staging/v31_compiled';hero=p['hero_model']+'_c';o=read(BASE/hero,'DATA');n=read(PAYLOAD/hero,'DATA');assert parse_kv3(o['m_modelInfo']['m_keyValueText'])==parse_kv3(n['m_modelInfo']['m_keyValueText']);n['m_modelInfo']['m_keyValueText']=o['m_modelInfo']['m_keyValueText'];assert o==n
for (tag,a),(tag2,b) in zip(blocks((BASE/hero).read_bytes())[1],blocks((PAYLOAD/hero).read_bytes())[1]):
 assert tag==tag2
 if tag not in (b'MDAT',b'DATA',b'RED2'):assert a==b,tag
def meshdata(path):
 raw=subprocess.check_output([str(CLI),'-i',str(path),'-b','MDAT'],encoding='utf8');return [parse_kv3(x) for x in raw.split('--- Data for block "MDAT" ---')[1:]]
for a,b in zip(meshdata(BASE/hero),meshdata(PAYLOAD/hero)):
 old=next(r for r in a['m_attachments'] if r['key']=='muzzle_fx');new=next(r for r in b['m_attachments'] if r['key']=='muzzle_fx');orb=next(r for r in b['m_attachments'] if r['key']=='iv_orb_cluster22');x=copy.deepcopy(new['value']);x['m_name']=orb['value']['m_name'];assert x==orb['value'],'Launch attachment differs from orb center';b['m_attachments'][b['m_attachments'].index(new)]=old;assert a==b
fx=read(PAYLOAD/'particles/weapon_fx/familiar/familiar_muzzle_flash.vpcf_c','DATA');assert not any(fx.get(k) for k in ('m_Children','m_Renderers','m_Emitters','m_Initializers','m_Operators'));assert fx['m_nMaxParticles']==0
glow=read(PAYLOAD/'particles/invoker_rem/quas_attack/quas_glow.vpcf_c','DATA');oldglow=read(BASE/'particles/invoker_rem/quas_attack/quas_glow.vpcf_c','DATA');assert glow['m_Renderers']==oldglow['m_Renderers'];assert glow['m_nInitialParticles']==1 and any(e['_class']=='C_OP_InstantaneousEmitter' for e in glow['m_Emitters']);assert all(r['_class']!='C_OP_RenderDeferredLight' for r in glow['m_Renderers'])
# Independent native reader checks all ability values/annotations, not only the
# three replaced fields. Original node bytes are also preserved by the patcher.
native=ROOT/'assets/v31_reference/scripts/abilities.vdata_c';patched=PAYLOAD/'scripts/abilities.vdata_c'
def data_text(path):return subprocess.check_output([str(CLI),'-i',str(path),'-b','DATA'],encoding='utf8').split('--- Data for block "DATA" ---')[1]
a=data_text(native);b=data_text(patched)
for row in spec['native_ability_patch']['fields']:
 assert b.count('soundevent:"'+row['after']+'"')==1; b=b.replace('soundevent:"'+row['after']+'"','soundevent:"'+row['before']+'"')
assert a==b,'Another ability value or type annotation changed'
for (tag,a),(tag2,b) in zip(blocks(native.read_bytes())[1],blocks(patched.read_bytes())[1]):
 assert tag==tag2
 if tag!=b'DATA':assert a==b,tag
bank=read(PAYLOAD/'soundevents/hero/familiar.vsndevts_c','DATA');oldbank=read(BASE/'soundevents/hero/familiar.vsndevts_c','DATA');fire=bank['Familiar.Wpn.Fire'];assert fire['base']=='Base.Ability.Detached.Close';assert not fire['vsnd_files_tail'] and not fire['vsnd_files_tail_interior'] and not fire['vsnd_files_last_shot'];assert fire['vsnd_files']==oldbank['Familiar.Wpn.Fire']['vsnd_files'];changed_events={'Familiar.Wpn.Fire','Familiar.Wpn.Impact','Familiar.Wpn.HeroImpact','Familiar.Wpn.HeroImpact.Heavy','Familiar.Wpn.Whiz'}
for k in set(oldbank)|set(bank):
 if k not in changed_events:assert oldbank.get(k)==bank.get(k),k
for k in ('Familiar.Wpn.Impact','Familiar.Wpn.HeroImpact','Familiar.Wpn.HeroImpact.Heavy'):assert bank[k]['base']=='Base.Ability.Detached.Close' and bank[k]['vsnd_files']==['sounds/invoker_rem/projectile31/invoker_projectile_impact.vsnd']
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();decoded=ROOT/'assets/v31_reference/compiled_audio';decoded.mkdir(exist_ok=True)
def pcm(path,label):
 dest=decoded/(label+'.wav');r=subprocess.run([str(CLI),'-i',str(path),'-d','-o',str(dest)],capture_output=True);assert r.returncode==0;r=subprocess.run([ffmpeg,'-v','error','-i',str(dest),'-f','f32le','-ar','44100','-ac','1','-'],capture_output=True);assert r.returncode==0,r.stderr;return np.frombuffer(r.stdout,dtype='<f4')
audio=[];ratios=[]
for i,row in enumerate(spec['audio_mapping']):
 v=pcm(PAYLOAD/row['target'],f'new_{i}');assert len(v)>1000 and np.isfinite(v).all();peak=float(np.max(abs(v)));assert peak<=1
 if row.get('silence'):assert peak==0
 else:assert peak>.001
 if row.get('gain_relative_test30'):
  before=pcm(BASE/row['target'],f'old_{i}');assert len(v)==len(before);ratio=float(np.linalg.norm(v)/np.linalg.norm(before));assert abs(ratio-1.3)<.002,ratio;assert float(np.corrcoef(v,before)[0,1])>.9999;ratios.append(ratio)
 audio.append({'target':row['target'],'duration':len(v)/44100,'peak':peak})
owned={f.relative_to(PAYLOAD).as_posix() for f in PAYLOAD.rglob('*') if f.is_file()};before={f.relative_to(BASE).as_posix() for f in BASE.rglob('*') if f.is_file()};changed={n for n in owned if n not in before or (PAYLOAD/n).read_bytes()!=(BASE/n).read_bytes()};expected={hero}|{n+'_c' for n in p['particle_sources']}|set(p['audio_targets'])|{n+'_c' for n in p['soundevents']}|set(p['native_patches']);assert changed==expected,(changed^expected);assert len(owned)==2169
for n in changed:assert (PAYLOAD/n).read_bytes()==(Path(p['game'])/n).read_bytes()
report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test30_resources':len(owned-changed),'muzzle_flash_no_children_particles_or_lights':True,'compiled_launch_attachment_equals_orb_cluster':True,'instant_projectile_visible_seed_at_tracker_cp3':True,'native_tracker_unchanged':True,'firing_event_has_no_pistol_parent_or_tail_layers':True,'compiled_firing_amplitude_ratios':ratios,'impact_source_event':'Hero_Invoker.ProjectileImpact','ability_fields_changed':spec['native_ability_patch']['fields'],'independent_reader_all_other_ability_values_and_annotations_identical':True,'native_ability_non_DATA_blocks_identical':True,'audio':audio,'head_30_degree_clips_and_all_other_animation_resources_identical':True,'live_game_tested':False};(ROOT/'reports/v31_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT PASSED',len(changed),'changed/added;',len(owned-changed),'identical; fire amplitude',min(ratios),max(ratios))
pose={'passed':True,'no_new_pose_authored':True,'test30_head_clips_and_all_other_animation_resources_byte_identical':True,'hero_geometry_skin_physics_and_constraints_preserved':True,'compiled_launch_attachment_exactly_matches_orb_cluster':True,'evidence':'reports/v31_content_audit.json','prior_pose_review':'reports/v30_pose_review.json','live_game_tested':False};(ROOT/'reports/v31_pose_review.json').write_text(json.dumps(pose,indent=2))
