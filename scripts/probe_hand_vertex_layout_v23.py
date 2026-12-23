exec(open('scripts/probe_v23_native_animation.py').read().split("d=dm.load")[0])
p=json.loads(Path('config/runtime_v23_plan.json').read_text()) if False else None
import json
p=json.loads(Path('config/runtime_v23_plan.json').read_text());d=dm.load(str(Path(p['content'])/p['hero_source_before']));v=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Body')['currentState']
print([(k,len(v[k])) for k in v.keys() if '$0' in k]);print('pos identity',list(v['position$0Indices'])==list(range(len(v['position$0Indices']))));print('normal identities',list(v['normal$0Indices'])[:20]);print('pos values same shared',len(set(v['position$0Indices'])))
