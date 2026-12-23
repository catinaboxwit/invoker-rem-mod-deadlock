"""Compare actual compiled render geometry/skin against the previous model."""
import json,math,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def load(file):
    path=ROOT/'assets/compiled_review'/file;doc=json.loads(path.read_text())
    buffers=[(path.parent/b['uri']).read_bytes() for b in doc['buffers']]
    def accessor(index):
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        count={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        fmt,size={5126:('f',4),5125:('I',4),5123:('H',2),5121:('B',1),5122:('h',2)}[a['componentType']]
        offset=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',size*count)
        return [struct.unpack_from('<'+fmt*count,buffers[v['buffer']],offset+i*stride) for i in range(a['count'])]
    rows=[]
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        skin=doc['skins'][node['skin']] if 'skin' in node else None
        joints=[doc['nodes'][j]['name'] for j in skin['joints']] if skin else []
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            material=doc['materials'][primitive['material']]['name'] if 'materials' in doc and 'material' in primitive else primitive.get('material',-1)
            attr=primitive['attributes'];row={'material':material,
                'positions':accessor(attr['POSITION']),'indices':accessor(primitive['indices'])}
            if joints:
                joint_indices=accessor(attr['JOINTS_0']);weights=accessor(attr['WEIGHTS_0'])
                row['skin']=[{joints[i]:w for i,w in zip(indices,ws) if w>1e-7} for indices,ws in zip(joint_indices,weights)]
            rows.append(row)
    return rows

if __name__=='__main__':
    old=load('v10_persona_motion.gltf');new=load('v13_secondary_motion.gltf')
    assert len(old)==len(new)
    position_error=weight_error=0.;vertices=0
    for a,b in zip(old,new):
        assert a['material']==b['material'] and len(a['positions'])==len(b['positions'])
        assert a['indices']==b['indices']
        position_error=max(position_error,max(math.dist(x,y) for x,y in zip(a['positions'],b['positions'])))
        for x,y in zip(a.get('skin',[]),b.get('skin',[])):
            weight_error=max(weight_error,max(abs(x.get(n,0)-y.get(n,0)) for n in set(x)|set(y)))
        vertices+=len(a['positions'])
    assert position_error<1e-5 and weight_error<1e-5,(position_error,weight_error)
    out={'passed':True,'compiled_primitives':len(new),'vertices':vertices,'maximum_position_difference_m':position_error,
         'maximum_skin_weight_difference':weight_error,'triangle_indices_identical':True,
         'geometry_source':'Actual Source2Viewer exports of compiled test.10/test.13 models; no physics executed.'}
    (ROOT/'reports/v13_compiled_mesh_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
