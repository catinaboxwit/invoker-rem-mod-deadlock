exec(open('scripts/probe_orbs_v22.py').read().split("print('model keys'")[0])
from scipy.spatial.transform import Rotation
world={}
def visit(e,parent):
 if 'transform' in e:
  t=e['transform'];mat=np.eye(4);mat[:3,:3]=Rotation.from_quat(list(t['orientation'])).as_matrix();mat[:3,3]=list(t['position']);parent=parent@mat;world[e.name]=parent
 for c in e.get('children',[]):visit(c,parent)
visit(m,np.eye(4));print(world['hand_R'])
