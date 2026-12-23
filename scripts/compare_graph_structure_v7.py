exec((__import__('pathlib').Path(__file__).parent/'compare_runtime_graphs_v7.py').read_text().split('for original,modpath')[0])
def canonical(d):
 nodes={n['m_nNodeIdx']:n for n in d['m_nodes']}
 counts=collections.Counter();labels={}
 for n in nodes.values():
  c=n['_class'];labels[n['m_nNodeIdx']]=c+str(counts[c]);counts[c]+=1
 def norm(v,k=''):
  if isinstance(v,dict):return {key:norm(val,key) for key,val in v.items() if key!='m_nNodeIdx'}
  if isinstance(v,list):return [norm(x,k) for x in v]
  if isinstance(v,int) and v>=0 and (k.endswith('NodeIdx') or k.endswith('NodeIndices') or k=='m_nInputValueNodeIdx'):return labels.get(v,('BAD',v))
  return v
 return {labels[i]:norm(n) for i,n in nodes.items()}
for original,modpath in paths.items():
 a,b=read(out/(original.split('/')[-1]+'_c')),read(addon/(modpath+'_c'))
 ca,cb=canonical(a),canonical(b)
 if collections.Counter(n['_class'] for n in a['m_nodes'])!=collections.Counter(n['_class'] for n in b['m_nodes']):continue
 dif=[(k,key,str(v)[:500],str(cb.get(k,{}).get(key))[:500]) for k,n in ca.items() for key,v in n.items() if v!=cb.get(k,{}).get(key)]
 if dif:print(original, json.dumps(dif),flush=True)
