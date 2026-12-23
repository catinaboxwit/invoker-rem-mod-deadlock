"""Bake existing dragon-life guide tracks into body clips, requiring no new mask."""
import json,math,importlib.util,bisect,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('dmxdata',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
plan=json.loads((Path(sys.argv[sys.argv.index('--plan')+1]) if '--plan' in sys.argv else ROOT/'config/runtime_v9_plan.json').read_text());guides=set(json.loads((ROOT/'config/runtime_dragon_life.json').read_text())['guides']);banks={}
for state in ('idle','move'):
 d=dm.load(str(ROOT/f'staging/content/models/invoker_rem/clips/dragon_{state}.dmx'));clip=next(e for e in d.elements if e.type=='DmeChannelsClip')
 banks[state]={c['toElement'].name:c['log']['layers'][0] for c in clip['channels'] if c['toAttribute']=='orientation' and c['toElement'].name in guides}
 assert set(banks[state])==guides
def sample(layer,t):
 times=[float(v) for v in layer['times']];values=layer['values'];t%=times[-1] if times[-1]>0 else 1
 i=max(0,min(len(times)-2,bisect.bisect_right(times,t)-1));a=list(values[i]);b=list(values[min(i+1,len(values)-1)])
 if sum(x*y for x,y in zip(a,b))<0:b=[-v for v in b]
 f=(t-times[i])/(times[i+1]-times[i]) if len(times)>1 and times[i+1]>times[i] else 0
 q=[x+(y-x)*f for x,y in zip(a,b)];length=math.sqrt(sum(v*v for v in q));return dm.Quaternion([v/length for v in q])
done=set();reports=[]
for row in plan['clips']:
 if row['dmx'] in done:continue
 done.add(row['dmx']);state='move' if row['action'].startswith('Invoker_Run_') else 'idle';path=Path(plan['content'])/row['dmx'];d=dm.load(str(path));clip=next(e for e in d.elements if e.type=='DmeChannelsClip');count=0
 for c in clip['channels']:
  name=c['toElement'].name
  if c['toAttribute']!='orientation' or name not in guides:continue
  def source_time(i):
   if plan.get('stability_mode') and row.get('cyclic'):return (1-math.cos(2*math.pi*i/(row['frames']-1)))*row['duration']/4
   return i/row['fps']
  layer=c['log']['layers'][0];layer['times']=dm.make_array([dm.Time(i/row['fps']) for i in range(row['frames'])],dm.Time);layer['values']=dm.make_array([sample(banks[state][name],source_time(i)) for i in range(row['frames'])],dm.Quaternion);count+=1
 assert count==16,(row['dmx'],count)
 d.write(str(path),'binary',9);reports.append({'dmx':row['dmx'],'state':state,'guide_tracks':count})
(ROOT/('reports/'+plan.get('build_tag','v9')+'_baked_dragon_guides.json')).write_text(json.dumps({'passed':True,'clips':reports,'new_skeleton_or_mask_required':False},indent=2));print('BAKED dragon guide tracks into',len(reports),'timed animation sources')
