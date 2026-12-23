exec((__import__('pathlib').Path(__file__).parent/'compare_runtime_graphs_v7.py').read_text().split('for original,modpath')[0])
for original,modpath in paths.items():
 a,b=read(out/(original.split('/')[-1]+'_c')),read(addon/(modpath+'_c'))
 ca=collections.defaultdict(list);cb=collections.defaultdict(list)
 for n in a['m_nodes']:ca[n['_class']].append(n)
 for n in b['m_nodes']:cb[n['_class']].append(n)
 for cls,an in ca.items():
  if len(an)!=len(cb[cls]):continue
  for i,(x,y) in enumerate(zip(an,cb[cls])):
   for k in x:
    if k.endswith(('Idx','Indices')) or k in ('m_nNodeIdx','m_stateDefinitions','m_layerDefinition','m_transitionDefinitions','m_resources'):continue
    if x[k]!=y.get(k):print(original.split('/')[-1],cls,i,k,str(x[k])[:350],'=>',str(y.get(k))[:350])
