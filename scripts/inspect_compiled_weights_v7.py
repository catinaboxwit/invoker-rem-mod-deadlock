import json,struct,collections,pathlib
p=pathlib.Path('assets/compiled_review/runtime_compiled.gltf')
d=json.loads(p.read_text());bins=[(p.parent/b['uri']).read_bytes() for b in d['buffers']]
names=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
fmt={5121:'B',5123:'H',5125:'I',5126:'f'};sz={'VEC4':4,'VEC3':3,'VEC2':2,'SCALAR':1}
def read(i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];f='<'+fmt[a['componentType']]*sz[a['type']];n=struct.calcsize(f)
 return [struct.unpack_from(f,bins[v['buffer']],v.get('byteOffset',0)+a.get('byteOffset',0)+j*v.get('byteStride',n)) for j in range(a['count'])]
for m in d['meshes']:
 for pr in m['primitives']:
  c=collections.Counter();j=read(pr['attributes']['JOINTS_0']);w=read(pr['attributes']['WEIGHTS_0'])
  for js,ws in zip(j,w):
   for ji,wi in zip(js,ws):c[names[ji]]+=wi
  print(d['materials'][pr['material']]['name'],c.most_common(20))
