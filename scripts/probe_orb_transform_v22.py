exec(open('scripts/probe_orbs_v22.py').read().split("print('model keys'")[0])
print('modelt',dict(m['transform']))
for e in d.elements:
 if e.type=='DmeMesh':print(e.name,dict(e['transform']))
