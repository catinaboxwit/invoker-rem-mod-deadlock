"""Read installed English dialogue and voice/response inventories; no game writes."""
import csv,json,re,struct,subprocess,collections
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from audit_installed_animation import entries,read_entry

OUT=ROOT/'tests/voice_topic_test01';REF=ROOT/'assets/voice_test/reference';OUT.mkdir(parents=True,exist_ok=True)
DOTA=Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk')
REM=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
CAP=REM.parent/'resource/localization/citadel_generated_vo/citadel_generated_vo_english.txt'
def tokens(text):
 return {k.lower():v.replace('\\"','"').replace('\\n','\n') for k,v in re.findall(r'"([^"\n]+)"\s+"((?:[^"\\]|\\.)*)"',text)}
def dump(name,path):
 text=subprocess.check_output([str(CLI),'-i',str(path),'-b','DATA'],encoding='utf8')
 (OUT/'inventory'/name).write_text(text,encoding='utf8');return parse_kv3(text[text.index('<!--'):])
def table(name,rows):
 with (OUT/'inventory'/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def duration_v4(raw):
 size,header,version,offset,count=struct.unpack_from('<IHHII',raw)
 assert header==12 and version==4,version
 for i in range(count):
  at=8+offset+12*i;tag,rel,length=struct.unpack_from('<4sII',raw,at)
  if tag==b'DATA':return struct.unpack_from('<f',raw,at+4+rel+12)[0]
 raise ValueError('Missing DATA')
def main():
 (OUT/'inventory').mkdir(exist_ok=True);di=entries(DOTA);ri=entries(REM)
 source='resource/subtitles/subtitles_invoker_english.txt';subs=read_entry(DOTA,di[source]).decode('utf-8-sig');dt=tokens(subs);rt=tokens(CAP.read_text(encoding='utf-8-sig'))
 events=dump('rem_soundevents.kv3',REF/'deadlock/soundevents/vo/generated_vo_hero_familiar.vsndevts_c')
 groups=collections.defaultdict(set)
 def walk(value,names=()):
  if isinstance(value,dict):
   if value.get('m_name'):names=names+(value['m_name'],)
   if value.get('m_type')=='SPEAK':groups[value.get('m_value','')].update(names)
   for child in value.values():walk(child,names)
  elif isinstance(value,list):
   for child in value:walk(child,names)
 for n in ('generated_response_rules_hero_familiar','generated_response_rules_hero_familiar_asleep','response_rules_familiar','response_rules_familiar_asleep'):
  doc=dump(n+'.kv3',REF/f'deadlock/scripts/talker/{n}.vrr_c');walk(doc)
 eventbyfile=collections.defaultdict(list)
 for key,event in events.items():
  if not isinstance(event,dict):continue
  paths=event.get('vsnd_files',[]);paths=[paths] if isinstance(paths,str) else paths
  for path in paths:
   if path.startswith('sounds/vo/familiar/'):
    eventbyfile[path+'_c'].append({'event':key,'text':rt.get(key,''),'duration':event.get('vsnd_duration'),'groups':sorted(groups[key])})
 rem=[]
 for path in sorted(n for n in ri if n.startswith('sounds/vo/familiar/') and n.endswith('.vsnd_c')):
  refs=eventbyfile[path];texts=list(dict.fromkeys(r['text'] for r in refs if r['text']))
  rem.append({'path':path,'text':' | '.join(texts),'events':[r['event'] for r in refs],
   'duration':next((r['duration'] for r in refs if r['duration']),None),'response_groups':sorted({g for r in refs for g in r['groups']})})
 persona=[]
 for path in sorted(n for n in di if n.startswith('sounds/vo/invoker/') and ('/kidvo_' in n or '/kidvoker_' in n) and n.endswith('.vsnd_c')):
  stem=Path(path).name.removesuffix('.vsnd_c');text=dt.get('invoker_'+stem,dt.get(stem,''))
  persona.append({'path':path,'text':text,'duration':duration_v4(read_entry(DOTA,di[path]))})
 report={'rem':rem,'persona':persona,'sources':{'deadlock_vpk':str(REM),'dota_vpk':str(DOTA),'rem_dialogue':str(CAP),'persona_dialogue':source},'read_only_game_files':True}
 (OUT/'inventory/voices.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
 table('rem_dialogue.csv',[dict(r,events='; '.join(r['events']),response_groups='; '.join(r['response_groups'])) for r in rem]);table('persona_dialogue.csv',persona)
 print(json.dumps({'rem_files':len(rem),'rem_with_dialogue':sum(bool(r['text']) for r in rem),'persona_files':len(persona),'persona_with_dialogue':sum(bool(r['text']) for r in persona)},indent=2))
if __name__=='__main__':main()
