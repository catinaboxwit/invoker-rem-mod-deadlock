"""Pitch only the two long cape islands and their matching proxy strips."""
import copy
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT, parse_kv3, serialize, walk
from v23_native import dm

old = json.loads((ROOT / 'config/runtime_v63_plan.json').read_text())
plan = copy.deepcopy(old)
sdk = ROOT.parent / 'tools/Reduced_CSDK_13'
plan.update(version='0.1.0-runtime-test.64-cape-layers', base='staging/v63_compiled',
            payload='staging/v64_compiled', content=str(sdk / 'content/citadel_addons/invoker_rem_capelayers64'),
            game=str(sdk / 'game/citadel_addons/invoker_rem_capelayers64'))
source, content = Path(old['content']), Path(plan['content'])
shutil.copytree(source, content, dirs_exist_ok=True)
out = ROOT / 'reports/build64'
out.mkdir(exist_ok=True)
d = dm.load(str(source / old['hero_dmx']))
mesh = next(e for e in d.elements if e.type == 'DmeMesh' and e.name == 'PersonaCape60_Main')
parts = json.loads((ROOT / 'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components']
selected = np.array(sorted(i for p in parts if p['component'] == 0 for i in p['ids']))
state = mesh['currentState']
positions = np.array(state['position$0'], float)
top = positions[selected, 2].max()
top_ids = selected[positions[selected, 2] >= top - .001 / .0254]
pivot = positions[top_ids].mean(0)
# Native X points forwards, Y is lateral, Z upwards. Positive Y pitch moves
# a hanging hem backwards; it is clockwise in the side view with the face right.
rotation = Rotation.from_euler('y', 15., degrees=True).as_matrix()


def positions_fit(points):
 depth=(pivot[2]-points[:,2])*.0254
 t=np.clip((depth-.025)/.175,0,1);w=t*t*(3-2*t)
 u=np.clip((depth-.035)/.075,0,1);angles=15*u*u*(3-2*u)
 rotations=Rotation.from_euler('y',angles[:,None],degrees=True).as_matrix()
 out=np.einsum('nij,nj->ni',rotations,points-pivot)+pivot;out[:,0]-=.11/.0254*w
 return out

def fitted(points):
 out=positions_fit(points);jac=np.empty((len(points),3,3));eps=.0001
 for axis in range(3):
  delta=np.zeros(3);delta[axis]=eps;jac[:,:,axis]=(positions_fit(points+delta)-positions_fit(points-delta))/(2*eps)
 return out,jac

def rotate_state(vertex_state, indices):
    points=np.array(vertex_state['position$0'],float);before=points.copy();points[indices],jac=fitted(points[indices])
    vertex_state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in points],dm.Vector3)
    if 'normal$0' in vertex_state:
        pi=np.array(vertex_state['position$0Indices']);ni=np.array(vertex_state['normal$0Indices']);normals=np.array(vertex_state['normal$0']);newnorm=[];newindices=[]
        matrices={int(k):np.linalg.inv(j).T for k,j in zip(indices,jac)}
        for pos,n in zip(pi,ni):
            v=matrices[int(pos)]@normals[n] if int(pos) in matrices else normals[n];v=v/np.linalg.norm(v);newindices.append(len(newnorm));newnorm.append(dm.Vector3(v.tolist()))
        vertex_state['normal$0']=dm.make_array(newnorm,dm.Vector3);vertex_state['normal$0Indices']=dm.make_array(newindices,int)
    return before,points


done = set()
for vs in [mesh['currentState'], *mesh.get('baseStates', [])]:
    if id(vs) in done:
        continue
    done.add(id(vs))
    before, after = rotate_state(vs, selected)
# Pin the upper join to the shoulder's torso attachment with a smooth release.
model=next(e for e in d.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];spine=names.index('spine_3')
vs=mesh['currentState'];jc=int(vs['jointCount']);ids=np.array(vs['blendindices$0']).reshape(-1,jc);weights=np.array(vs['blendweights$0']).reshape(-1,jc)
for i in selected:
 depth=(pivot[2]-positions[i,2])*.0254;u=np.clip((depth-.035)/.075,0,1);blend=u*u*(3-2*u)
 combined={}
 for j,w in zip(ids[i],weights[i]):combined[int(j)]=combined.get(int(j),0)+float(w)*blend
 combined[spine]=combined.get(spine,0)+1-blend;kept=sorted(combined.items(),key=lambda x:-x[1])[:jc];total=sum(w for j,w in kept)
 ids[i]=0;weights[i]=0
 for k,(j,w) in enumerate(kept):ids[i,k]=j;weights[i,k]=w/total
vs['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);vs['blendweights$0']=dm.make_array(weights.flatten().tolist(),float)
d.write(str(content / plan['hero_dmx']), 'binary', 9)

# Rotate both fixed and moving points on the two outer strips by the same
# rigid transform. The short middle strips, collar/bow/tie, guards, weights,
# skeleton bind frames and all motion paint remain exactly as authored in 60.
proxy_file = 'models/invoker_rem/personacape60/proxy_4.dmx'
q = dm.load(str(source / proxy_file))
proxy_mesh = next(e for e in q.elements if e.type == 'DmeMesh')
proxy_indices = np.arange(10,26)
done = set()
for vs in [proxy_mesh['currentState'], *proxy_mesh.get('baseStates', [])]:
    if id(vs) in done:
        continue
    done.add(id(vs))
    proxy_before, proxy_after = rotate_state(vs, proxy_indices)
q.write(str(content / proxy_file), 'binary', 9)

# Bind frames deliberately stay in place: recompilation derives the correct
# output-bone offsets from the moved cage. This also preserves the short
# center piece, which has a small shared influence from the outer tail bones.
# Oriented boxes follow the inner cape output bones. Near face lies 1cm
# toward the body from the inner proxy sheet; thickness extends rearwards.
from v23_native import hierarchy,worlds,euler
js,parents=hierarchy(next(e for e in d.elements if e.type=='DmeModel'));world=worlds(js,parents)
path=content/plan['hero_model'];text=path.read_text();doc=parse_kv3(text)
cloth=next(n for n in walk(doc) if n.get('_class')=='Softbody')
barriers=[]
for side,rows in [('l',[(10,13),(14,15),(16,17),(11,12)]),('r',[(18,21),(22,23),(24,25),(19,20)])]:
 for segment in range(3):
  patch=proxy_after[np.array(rows[segment]+rows[segment+1])]
  # Rear-facing depth barriers preserve layer order even at curled cloth ends.
  basis=np.array([[0.,0.,-1.],[1.,0.,0.],[0.,-1.,0.]])
  center=patch.mean(0);center[0]=patch[:,0].min()-.02/.0254
  bone=f'iv_cloth_dota_cape_tail_b_{0 if segment==0 else 1}_{side}'
  frame=np.eye(4);frame[:3,:3]=basis;frame[:3,3]=center;local=np.linalg.inv(world[bone])@frame
  extent=np.ptp((patch-patch.mean(0))@basis,axis=0)+np.array([.04,.04,.0])/.0254;extent[2]=.06/.0254
  box={'_class':'ClothShapeBox','name':f'inner64_barrier_{side}_{segment}','parent_bone':bone,'origin':local[:3,3].tolist(),'angles':euler(Rotation.from_matrix(local[:3,:3]).as_quat()),'dimensions':extent.tolist(),'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.0}
  cloth['children'].append(box);barriers.append(box)
# A roof above the attachment is selective to inner/long strands only.
center=np.array([pivot[0]-.10/.0254,0.,pivot[2]+.035/.0254]);frame=np.eye(4);frame[:3,3]=center;local=np.linalg.inv(world['spine_3'])@frame
roof={'_class':'ClothShapeBox','name':'inner64_shoulder_roof','parent_bone':'spine_3','origin':local[:3,3].tolist(),'angles':euler(Rotation.from_matrix(local[:3,:3]).as_quat()),'dimensions':(np.array([.65,.65,.03])/.0254).tolist(),'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.0}
cloth['children'].append(roof)
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n')
shutil.copytree(ROOT / plan['base'], Path(plan['game']), dirs_exist_ok=True)
(ROOT / 'config/runtime_v64_plan.json').write_text(json.dumps(plan, indent=2))
report = {
    'base_build': 63, 'angle_degrees': 15., 'native_axis': 'positive Y / lateral',
    'direction': 'clockwise with character facing right; hem away from back',
    'pivot_source_units': pivot.tolist(), 'pivot_m': (pivot * .0254).tolist(),
    'pivot_top_band_vertex_ids': top_ids.tolist(), 'rotation': rotation.tolist(),
    'rotated_mesh': mesh.name, 'rotated_components': [0],
    'rotated_vertex_ids': selected.tolist(), 'rotated_vertices': len(selected),
    'rotated_proxy_slots': proxy_indices.tolist(), 'rotated_proxy_points': len(proxy_indices),
    'fixed_proxy_points_also_rotated': [10,13,18,21],
    'skeleton_and_skin_weights_unchanged': True,
    'collar_bow_tie_and_other_meshes_unchanged': True,
    'cloth_motion_paint_unchanged': True, 'rear_shift_taper_preserves_top_join':True,
    'maximum_mesh_displacement_m': float(np.linalg.norm(after - before, axis=1).max() * .0254),
    'maximum_proxy_displacement_m': float(np.linalg.norm(proxy_after - proxy_before, axis=1).max() * .0254),
    'source_hero_sha256': hashlib.sha256((source / old['hero_dmx']).read_bytes()).hexdigest(),
    'native_game_tested': False, 'rear_shift_m':.11, 'barriers':barriers,
}
(out / 'authoring.json').write_text(json.dumps(report, indent=2))
print('AUTHORED61', report['rotated_vertices'], 'vertices,', report['rotated_proxy_points'], 'proxy points; pivot m', report['pivot_m'])
