import json,struct,numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R
p=Path('assets/compiled_review/v24_open_book.gltf');g=json.loads(p.read_text());bs=[(p.parent/b['uri']).read_bytes() for b in g['buffers']]
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];size={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];fmt={5126:'f',5125:'I',5123:'H'}[a['componentType']];step=struct.calcsize(fmt)*size;off=v.get('byteOffset',0)+a.get('byteOffset',0);return np.array([struct.unpack_from('<'+fmt*size,bs[v['buffer']],off+j*v.get('byteStride',step)) for j in range(a['count'])])
prim=g['meshes'][-1]['primitives'][0];positions=acc(prim['attributes']['POSITION']);ids=np.unique(acc(prim['indices']).ravel());native=positions[ids][:,[0,2,1]];native[:,1]*=-1;src=np.load('reports/v24_book_authored_poses.npz')['positions'][0,:1792]*.0254
for angle in [0,90,-90,180]:
 C=R.from_euler('z',angle,degrees=True).as_matrix();print(angle,cKDTree(src@C.T).query(native)[0].max())
