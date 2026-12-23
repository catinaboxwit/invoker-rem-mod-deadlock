"""Apply the requested additional 30-degree reading head lift over test.29."""
import json,shutil,subprocess,re
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,save
from v23_native import dm,channels,set_layer,R
from inspect_secondary_motion import read
from package_dmm import pack
prior=json.loads((ROOT/'config/runtime_v29_plan.json').read_text());p=json.loads(json.dumps(prior));p['version']='0.1.0-runtime-test.30-head-up-30';p['base']='staging/v29_compiled'
for k in ('content','game'):
 p[k]=p[k].replace('invoker_rem_book29','invoker_rem_book30');shutil.copytree(prior[k],p[k],dirs_exist_ok=True)
axis=np.array(json.loads((ROOT/'config/v29_eye_frame.json').read_text())['right_head_local']);axis/=np.linalg.norm(axis);records=[]
for row,old in zip(p['clips'],prior['clips']):
 row['dmx']='models/invoker_rem/book30/'+row['name']+'.dmx';doc=dm.load(str(Path(prior['content'])/old['dmx']));c=channels(doc);layer=c[('head','orientation')]['log']['layers'][0];values=[];samples=[]
 for time,q in zip(layer['times'],layer['values']):
  t=float(time);u=1. if row['name']=='out_of_combat_stand_idle' else max(0.,min(1.,(t-.8)/.4));u=u*u*(3-2*u);rot=R.from_quat(list(q))*R.from_rotvec(-axis*np.deg2rad(30*u));v=rot.as_quat()
  if values and np.dot(values[-1],v)<0:v=-v
  values.append(v);samples.append({'time':t,'additional_upward_rotation_degrees':30*u})
 set_layer(c[('head','orientation')],values);dest=Path(p['content'])/row['dmx'];dest.parent.mkdir(parents=True,exist_ok=True);doc.write(str(dest),'binary',9);clip=parse_kv3((Path(p['content'])/row['override']).read_text());clip['m_sourceFilename']=row['dmx'];save(Path(p['content'])/row['override'],clip);records.append({'clip':row['name'],'samples':samples})
 original_channels=channels(dm.load(str(Path(prior['content'])/old['dmx'])))
 for key in c:
  if key!=('head','orientation'):assert str(c[key]['log']['layers'][0])==str(original_channels[key]['log']['layers'][0]),key
(ROOT/'config/runtime_v30_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v30_head_lift.json').write_text(json.dumps({'additional_upward_rotation_degrees':30,'head_local_pitch_axis':axis.tolist(),'transition_seconds':[.8,1.2],'clips':records},indent=2));print('AUTHORED additional 30 degree upward head rotation',flush=True)
sdk=ROOT.parent/'tools/Reduced_CSDK_13'
for i,row in enumerate(p['clips']):
 log=ROOT/f'reports/v30_compile_{i:02}.log'
 with log.open('w') as out:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(Path(p['content'])/row['override']),'-game',str(sdk/'game/citadel'),'-nop4','-f'],stdout=out,stderr=subprocess.STDOUT)
 text=log.read_text(errors='replace');assert r.returncode==0 and '0 failed' in text and 'RESOURCE COMPILE ERROR' not in text
 a=read(ROOT/p['base']/(row['override']+'_c'),'DATA');b=read(Path(p['game'])/(row['override']+'_c'),'DATA')
 for k in ('m_nNumFrames','m_flDuration','m_bIsAdditive','m_skeleton','m_syncTrack','m_rootMotion','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):assert a[k]==b[k],k
 print('COMPILED',row['name'],flush=True)
payload=ROOT/'staging/v30_compiled';shutil.copytree(ROOT/p['base'],payload,dirs_exist_ok=True)
for row in p['clips']:shutil.copy2(Path(p['game'])/(row['override']+'_c'),payload/(row['override']+'_c'))
shutil.copy2(ROOT/'config/v29_skeletal_book.json',ROOT/'config/v30_skeletal_book.json')
for label in ('model','physics'):shutil.copy2(ROOT/f'reports/v29_{label}.json',ROOT/f'reports/v30_{label}.json')
pack(payload,ROOT/'reports/v30_review.vpk');review=ROOT/'staging/v30_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v29_review_game/gameinfo.gi').read_text().replace('v29_compiled','v30_compiled'));print('STAGED test30; only two clips replaced',flush=True)
