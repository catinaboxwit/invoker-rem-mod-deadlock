"""Check render geometry/weights and rest bind matrices after tail reparenting."""
import json,math,struct
from runtime_common import ROOT
from audit_v13_mesh import load
old=load('v14_drape_drag.gltf');new=load('v15_native_stability.gltf')
assert len(old)==len(new)==6
position_error=weight_error=0.
for a,b in zip(old,new):
    assert len(a['positions'])==len(b['positions']) and a['indices']==b['indices']
    position_error=max(position_error,max(math.dist(x,y) for x,y in zip(a['positions'],b['positions'])))
    for x,y in zip(a['skin'],b['skin']):weight_error=max(weight_error,max(abs(x.get(n,0)-y.get(n,0)) for n in set(x)|set(y)))
assert position_error<1e-5 and weight_error<1e-6,(position_error,weight_error)
path=ROOT/'assets/compiled_review/v15_native_stability.gltf';doc=json.loads(path.read_text())
buffers=[(path.parent/b['uri']).read_bytes() for b in doc['buffers']]
def multiply(a,b):return [[sum(a[r][k]*b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]
def matrix(values):return [[values[c*4+r] for c in range(4)] for r in range(4)]
def local(node):
    if 'matrix' in node:return matrix(node['matrix'])
    x,y,z,w=node.get('rotation',[0,0,0,1]);s=node.get('scale',[1,1,1]);p=node.get('translation',[0,0,0])
    m=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),p[0]],
       [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),p[1]],
       [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),p[2]],[0,0,0,1]]
    for r in range(3):
        for c in range(3):m[r][c]*=s[c]
    return m
parents={child:i for i,n in enumerate(doc['nodes']) for child in n.get('children',[])};world={}
def global_matrix(i):
    if i not in world:world[i]=multiply(global_matrix(parents[i]),local(doc['nodes'][i])) if i in parents else local(doc['nodes'][i])
    return world[i]
bind_error=0.;checked=0
for node_index,node in enumerate(doc['nodes']):
    if 'skin' not in node:continue
    skin=doc['skins'][node['skin']];a=doc['accessors'][skin['inverseBindMatrices']];v=doc['bufferViews'][a['bufferView']]
    start=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',64)
    for i,joint in enumerate(skin['joints']):
        inverse=matrix(struct.unpack_from('<16f',buffers[v['buffer']],start+i*stride))
        product=multiply(global_matrix(joint),inverse);expected=global_matrix(node_index)
        bind_error=max(bind_error,max(abs(product[r][c]-expected[r][c]) for r in range(4) for c in range(4)));checked+=1
assert bind_error<1e-4,bind_error
report={'passed':True,'compiled_primitives':6,'render_vertices':sum(len(p['positions']) for p in new),
        'maximum_position_difference_m':position_error,'maximum_skin_weight_difference':weight_error,
        'triangles_identical':True,'inverse_bind_matrices_checked':checked,'maximum_rest_skin_matrix_error':bind_error,
        'physics_engine_executed':False}
(ROOT/'reports/v15_compiled_mesh_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
