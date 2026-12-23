"""Depth-only cape relayer and torso-mounted rounded separator guards."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds
from fit_layer_order80 import source_layers,intersections

old=json.loads((ROOT/'config/runtime_v78_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.80-cape-layer-guards',base='staging/v78_compiled',payload='staging/v80_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_layers80'),game=str(sdk/'game/citadel_addons/invoker_rem_layers80'))
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True)
d=dm.load(str(source/p['hero_dmx']));meshes={e.name:e for e in d.elements if e.type=='DmeMesh'};layers=source_layers();fit=np.load(ROOT/'reports/build80/layer_fit.npz');fields={}
# Preserve authored smoothing groups while rotating their normals with the surface.
normal_code=(ROOT/'scripts/author_shirt_pocket78.py').read_text();normal_code=normal_code[normal_code.index(' # Weld equal'):normal_code.index(' if not affected:')]
from scipy.spatial.transform import Rotation
import textwrap
exec('def smooth_normals(mesh,state,before,after,changed,pi,ni,triangles):\n'+textwrap.indent(textwrap.dedent(normal_code),' '))
def move(mesh,offsets):
 seen=set()
 for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
  if id(state) in seen:continue
  seen.add(id(state));before=np.array(state['position$0']);after=before.copy();after[:,0]+=offsets/.0254;changed=np.flatnonzero(abs(offsets)>1e-10);pi=np.array(state['position$0Indices']);ni=np.array(state['normal$0Indices']);triangles=[]
  for fs in mesh['faceSets']:
   face=[]
   for corner in fs['faces']:
    if corner>=0:face.append(int(corner));continue
    for i in range(1,len(face)-1):triangles.append([face[0],face[i],face[i+1]])
    face=[]
  triangles=np.array(triangles);state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in after],dm.Vector3)
  if len(changed) and len(triangles):smooth_normals(mesh,state,before,after,changed,pi,ni,triangles)
for label,layer in layers.items():
 ids=fit[label+'_ids'];offset=fit[label+'_offset_m'];uv=layer['positions'][ids,1:];unique,idx=np.unique(np.round(uv,6),axis=0,return_index=True);linear=LinearNDInterpolator(unique,offset[idx]);nearest=NearestNDInterpolator(unique,offset[idx]);fields[label]=(linear,nearest)
 delta=np.zeros(len(layer['positions']));delta[ids]=offset;move(meshes[layer['mesh']],delta);layer['positions'][:,0]+=delta
 if label=='short':
  seen=set()
  for state in [meshes[layer['mesh']]['currentState'],*meshes[layer['mesh']].get('baseStates',[])]:
   if id(state) in seen:continue
   seen.add(id(state));pp=np.array(state['position$0']);pp[ids,2]-=.02/.0254;state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in pp],dm.Vector3)
  layer['positions'][ids,2]-=.02
 layer['triangles']=layer['positions'][layer['faces']];layer['tri_variables']=layer['faces']
d.write(str(content/p['hero_dmx']),'binary',9)
# Match cages to their render layer. Collar/front tie cages remain untouched.
for group in (0,4):
 rel=f'models/invoker_rem/personacape60/proxy_{group}.dmx';q=dm.load(str(source/rel));mesh=next(e for e in q.elements if e.type=='DmeMesh');pos=np.array(mesh['currentState']['position$0'])*.0254;delta=np.zeros(len(pos))
 for i,point in enumerate(pos):
  label='ribbon' if group==0 else 'short' if 10<=i<=25 else 'long';linear,nearest=fields[label];v=float(np.asarray(linear(point[1:])).item());delta[i]=v if np.isfinite(v) else float(np.asarray(nearest(point[1:])).item())
 if group==4:
  plane=json.loads((ROOT/'reports/build80/layer_fit.json').read_text())['flat_short_plane']
  for i in range(10,26):delta[i]=plane['anchor_x_m']+plane['slope_x_per_z']*(pos[i,2]-plane['anchor_z_m'])-pos[i,0]
 move(mesh,delta)
 if group==4:
  seen=set()
  for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
   if id(state) in seen:continue
   seen.add(id(state));pp=np.array(state['position$0']);pp[10:26,2]-=.02/.0254;state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in pp],dm.Vector3)
 q.write(str(content/rel),'binary',9)
# Replace the old reversed-order box barriers; retain roof, floor and shirt guards.
path=content/p['hero_model'];text=path.read_text();doc=parse_kv3(text);cloth=next(n for n in walk(doc) if n.get('_class')=='Softbody');removed=[n['name'] for n in cloth['children'] if (n.get('name','').startswith('inner64_barrier_') or n.get('name')=='inner64_shoulder_roof')];cloth['children']=[n for n in cloth['children'] if n.get('name','') not in removed]
j,parents=hierarchy(next(e for e in d.elements if e.type=='DmeModel'));bind=worlds(j,parents);inv=np.linalg.inv(bind['spine_3']);guards=[]
baseline=json.loads((ROOT/'reports/v78_physics.json').read_text())['m_pFeModel'];cage_points={}
for group in (0,4):
 q=dm.load(str(content/f'models/invoker_rem/personacape60/proxy_{group}.dmx'));qm=next(e for e in q.elements if e.type=='DmeMesh')
 for i,point in enumerate(qm['currentState']['position$0']):cage_points[f'$cloth_m{0 if group==0 else 1}p{i}']=np.array(point)*.0254
nodes=[]
for i in range(baseline['m_nStaticNodes'],baseline['m_nNodeCount']):
 n=baseline['m_CtrlName'][i]
 if n not in cage_points:continue
 k=i-baseline['m_nStaticNodes'];mask=baseline['m_TreeCollisionMasks'][k]|(128 if n.startswith('$cloth_m0p') else 0);nodes.append((n,cage_points[n],baseline['m_NodeCollisionRadii'][k]*.0254,mask))
import itertools
shifts=sorted([np.array(v)*.004 for v in itertools.product(range(-3,4),repeat=3)],key=lambda v:float(v@v))
def depth(label,y,z):
 hs=intersections(layers[label]['triangles'],layers[label]['tri_variables'],np.array([y,z]));return None if not hs else (min(x for x,c in hs),max(x for x,c in hs))
for inner,outer,mask in [('short','long',16),('long','ribbon',128),('short','ribbon',128)]:
 for y in np.arange(-.425,.426,.025):
  last=None
  for z in np.arange(.25,.926,.025):
   a,b=depth(inner,y,z),depth(outer,y,z)
   # Direct short/ribbon guard only where no intervening long cloth exists.
   if a is None or b is None or (inner=='short' and outer=='ribbon' and depth('long',y,z) is not None):last=None;continue
   gap=a[0]-b[1]
   if gap<.023:last=None;continue
   point=np.array([(a[0]+b[1])/2,y,z]);current=point
   if last is not None and np.linalg.norm(current-last)<.065:
    radius=.002;edge=current-last
    def clears(shift):
     for n,point,node_radius,node_mask in nodes:
      if not node_mask&mask:continue
      t=np.clip((point-last-shift)@edge/(edge@edge),0,1)
      if np.linalg.norm(point-(last+shift+t*edge))<node_radius+radius+.005:return False
     return True
    shift=next((v for v in shifts if clears(v)),None);assert shift is not None,(inner,outer,y,z);ends=[(inv@np.r_[(v+shift)/.0254,1])[:3].tolist() for v in (last,current)];name=f'layer80_{inner}_{outer}_{len(guards):03d}'
    shape={'_class':'ClothShapeCapsule','name':name,'parent_bone':'spine_3','point0':ends[0],'point1':ends[1],'radius0':radius/.0254,'radius1':radius/.0254,'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.0};cloth['children'].append(shape);guards.append({'name':name,'inner':inner,'outer':outer,'mask':mask,'native_endpoints_m':[(last+shift).tolist(),(current+shift).tolist()],'initial_cage_clearance_adjustment_m':shift.tolist(),'radius_m':radius,'source_shape':shape})
   last=current
# Fit underside protection to the actual rear capelet triangles, replacing flat roof.
mesh=meshes['PersonaCape60_CollarBowTie'];state=mesh['currentState'];pos=np.array(state['position$0'])*.0254;pi=np.array(state['position$0Indices']);faces=pi[np.array([i for fs in mesh['faceSets'] for i in fs['faces'] if i>=0]).reshape(-1,3)];structure=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_shoulder']['components'];ids=[i for c in structure if c['component'] in (0,1) for i in c['ids']];faces=faces[np.isin(faces,ids).all(1)];tri=pos[faces];tri=tri[(tri.mean(1)[:,0]<-.04)&(tri.mean(1)[:,2]>.78)&(tri.mean(1)[:,2]<1.02)];vertical=tri[:,:,[2,0,1]]
for x in np.arange(-.32,-.039,.035):
 last=None
 for y in np.arange(-.32,.321,.025):
  hits=intersections(vertical,np.arange(len(tri)*3).reshape(-1,3),np.array([x,y]))
  if not hits:last=None;continue
  point=np.array([x,y,min(z for z,c in hits)-.012])
  if last is not None and np.linalg.norm(point-last)<.05:
   edge=point-last;radius=.004;mask=176;safe=True
   for n,node,node_radius,node_mask in nodes:
    if not node_mask&mask:continue
    t=np.clip((node-last)@edge/(edge@edge),0,1)
    if np.linalg.norm(node-last-t*edge)<node_radius+radius+.005:safe=False;break
   if safe:
    ends=[(inv@np.r_[v/.0254,1])[:3].tolist() for v in (last,point)];name=f'capelet80_underside_{len(guards):03d}';shape={'_class':'ClothShapeCapsule','name':name,'parent_bone':'spine_3','point0':ends[0],'point1':ends[1],'radius0':radius/.0254,'radius1':radius/.0254,'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.0};cloth['children'].append(shape);guards.append({'name':name,'inner':'capelet','outer':'rear_layers','mask':mask,'native_endpoints_m':[last.tolist(),point.tolist()],'radius_m':radius,'source_shape':shape})
  last=point

path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n');shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v80_plan.json').write_text(json.dumps(p,indent=2))
(ROOT/'reports/build80/authoring.json').write_text(json.dumps({'base_build':78,'depth_only':True,'shirt_unchanged':True,'removed_reversed_barriers':removed,'guards':guards,'private_bow_bit':128,'stock_basis':'reports/build80/stock_clothing_comparison.json','native_cloth_tested':False},indent=2));print('AUTHORED79',len(guards),'capsules; removed',len(removed),'old barriers')
