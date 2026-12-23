"""Audit the exact test.29 resource delta, native contracts and audio payload."""
import json,copy,re,subprocess,hashlib
from pathlib import Path
import numpy as np
import imageio_ffmpeg
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read,CLI
from kv3_resource_writer import blocks
from v23_native import dm,channels
p=json.loads((ROOT/'config/runtime_v29_plan.json').read_text());oldplan=json.loads((ROOT/'config/runtime_v28_plan.json').read_text());BASE=ROOT/p['base'];PAYLOAD=ROOT/'staging/v29_compiled';GAME=Path(p['game']);CONTENT=Path(p['content']);hero=p['hero_model']+'_c';o=read(BASE/hero,'DATA');n=read(PAYLOAD/hero,'DATA');norm=copy.deepcopy(n);wi=o['m_modelSkeleton']['m_boneName'].index('weapon');assert n['m_modelSkeleton']['m_nFlag'][wi]==o['m_modelSkeleton']['m_nFlag'][wi]&~32;norm['m_modelSkeleton']['m_nFlag'][wi]=o['m_modelSkeleton']['m_nFlag'][wi];assert parse_kv3(o['m_modelInfo']['m_keyValueText'])==parse_kv3(norm['m_modelInfo']['m_keyValueText']);norm['m_modelInfo']['m_keyValueText']=o['m_modelInfo']['m_keyValueText'];assert o==norm,'Hero DATA changed beyond obsolete weapon attachment flag';assert read(BASE/hero,'PHYS')==read(PAYLOAD/hero,'PHYS')
ob=blocks((BASE/hero).read_bytes())[1];nb=blocks((PAYLOAD/hero).read_bytes())[1];assert len(ob)==len(nb)
for (k,a),(kk,b) in zip(ob,nb):
 assert k==kk
 if k not in (b'MDAT',b'RED2',b'DATA',b'RERL'):assert a==b,k
def refs(path):
 raw=subprocess.check_output([str(CLI),'-i',str(path)],encoding='utf8');return set(re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M))
assert refs(PAYLOAD/hero)==refs(BASE/hero)|{'particles/invoker_rem/hand22/hand_orbit.vpcf'}
def meshes(path):
 raw=subprocess.check_output([str(CLI),'-i',str(path),'-b','MDAT'],encoding='utf8');return [parse_kv3(re.sub(r'#\[.*?\]','[]',chunk,flags=re.S)) for chunk in raw.split('--- Data for block "MDAT" ---')[1:]]
attachments=[]
for a,b in zip(meshes(BASE/hero),meshes(PAYLOAD/hero)):
 old=next(r for r in a['m_attachments'] if r['key']=='muzzle_fx');new=next(r for r in b['m_attachments'] if r['key']=='muzzle_fx');assert new['value']['m_influenceNames'][0]=='hand_R';attachments.append(new);b['m_attachments'][b['m_attachments'].index(new)]=old;assert a==b,'Mesh data other than muzzle attachment changed'
clips=[]
for row,prior in zip(p['clips'],oldplan['clips']):
 a=read(BASE/(row['override']+'_c'),'DATA');b=read(PAYLOAD/(row['override']+'_c'),'DATA')
 for k in ('m_nNumFrames','m_flDuration','m_bIsAdditive','m_skeleton','m_syncTrack','m_rootMotion','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):assert a[k]==b[k],k
 ac=channels(dm.load(str(Path(oldplan['content'])/prior['dmx'])));bc=channels(dm.load(str(CONTENT/row['dmx'])));assert set(ac)==set(bc)
 for k in ac:
  if k!=('head','orientation'):assert str(ac[k]['log']['layers'][0])==str(bc[k]['log']['layers'][0]),k
 clips.append(row['name'])
radii=[]
for path in p['particle_sources']:
 a=read(BASE/(path+'_c'),'DATA');b=read(PAYLOAD/(path+'_c'),'DATA');assert a.get('m_Renderers')==b.get('m_Renderers');assert a.get('m_ConstantColor')==b.get('m_ConstantColor');assert abs(b['m_flConstantRadius']/a['m_flConstantRadius']-.25)<1e-6
 for ai,bi in zip(a['m_Initializers'],b['m_Initializers']):
  assert ai['_class']==bi['_class']
  if ai['_class']=='C_INIT_InitFloat' and ai.get('m_nOutputField',3)==3:
   for k in ('m_flRandomMin','m_flRandomMax','m_flLiteralValue'):
    if k in ai['m_InputValue']:assert abs(bi['m_InputValue'][k]-ai['m_InputValue'][k]*.25)<1e-5
  if ai['_class']=='C_INIT_RandomColor':assert ai==bi
  if ai['_class']=='C_INIT_CreationNoise' and ai.get('m_nFieldOutput',3)==3:
   for k in ('m_flOutputMin','m_flOutputMax'):assert abs(bi[k]-ai[k]*.25)<1e-5
  if '_flash_' in path or '_bloom_' in path:
   if bi['_class']=='C_INIT_CreateWithinSphere':assert bi['m_fRadiusMax']==0 and bi['m_LocalCoordinateSystemSpeedMax']==[0,0,0]
 radii.append({'particle':path,'radius_ratio':b['m_flConstantRadius']/a['m_flConstantRadius']})
bank='soundevents/hero/familiar.vsndevts_c';original=read(ROOT/'assets/v29_reference'/bank,'DATA');current=read(PAYLOAD/bank,'DATA');fire=current['Familiar.Wpn.Fire'];assert fire['tail_vol_offset_db']==-120 and fire['tail_interior_vol_offset_db']==-120
norm=copy.deepcopy(current);norm['Familiar.Wpn.Fire']['tail_vol_offset_db']=original['Familiar.Wpn.Fire']['tail_vol_offset_db'];norm['Familiar.Wpn.Fire']['tail_interior_vol_offset_db']=original['Familiar.Wpn.Fire']['tail_interior_vol_offset_db'];norm['Familiar.Wpn.Fire']['vsnd_duration']=original['Familiar.Wpn.Fire']['vsnd_duration'];assert norm==original
audio=json.loads((ROOT/'config/v29_attack_audio.json').read_text());ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();decoded=ROOT/'assets/v29_reference/compiled_audio';decoded.mkdir(exist_ok=True);hashes=[];audio_checks=[]
for i,row in enumerate(audio['mapping']):
 path=PAYLOAD/row['target'];dest=decoded/f'fire_{i+1}.wav';r=subprocess.run([str(CLI),'-i',str(path),'-d','-o',str(dest)],capture_output=True,text=True);assert r.returncode==0
 r=subprocess.run([ffmpeg,'-v','error','-i',str(dest),'-f','f32le','-ac','1','-ar','44100','-'],capture_output=True);assert r.returncode==0,r.stderr;v=np.frombuffer(r.stdout,dtype='<f4');assert len(v)>1000 and np.isfinite(v).all() and .001<float(np.max(abs(v)))<=1.;duration=len(v)/44100;assert abs(duration-row['duration'])<.05;hashes.append(hashlib.sha256(r.stdout).hexdigest());audio_checks.append({'target':row['target'],'variant':row['variant'],'duration':duration,'peak':float(np.max(abs(v)))})
assert len(set(hashes))==3
owned={f.relative_to(PAYLOAD).as_posix() for f in PAYLOAD.rglob('*') if f.is_file()};base={f.relative_to(BASE).as_posix() for f in BASE.rglob('*') if f.is_file()};changed={n for n in owned if n not in base or (BASE/n).read_bytes()!=(PAYLOAD/n).read_bytes()};expected={hero}|{r['override']+'_c' for r in p['clips']}|{r+'_c' for r in p['particle_sources']}|set(p['audio_targets'])|{bank};assert changed==expected,(changed^expected);assert len(owned)==2166
for name in changed:assert (PAYLOAD/name).read_bytes()==(GAME/name).read_bytes()
pose=json.loads((ROOT/'reports/v29_pose_review.json').read_text());assert pose['passed']
report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test28_resources':len(owned-changed),'hero_skin_geometry_physics_constraints_book_controls_unchanged':True,'muzzle_attachment_only_mesh_metadata_change':attachments,'head_orientation_only_clips':clips,'muzzle_radius_multiplier':.25,'muzzle_particles':radii,'all_colored_travel_and_impact_resources_unchanged':True,'native_fire_selection_retained_and_pistol_tails_suppressed':True,'distinct_original_attack_recordings':1,'compiled_pitch_variants':3,'audio':audio_checks,'pose':pose['eye_gaze'],'live_game_tested':False};(ROOT/'reports/v29_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT AUDIT PASSED',len(changed),'changed/added;',len(owned-changed),'identical;',len(set(hashes)),'compiled audio variants')
