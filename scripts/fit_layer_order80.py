"""Least-movement depth correction for body -> short -> long -> ribbon."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
from cape_support75 import constrained_worlds
from measure_rear_clearance76 import prepare,rear_depth
from measure_back_pocket78 import CLIPS

def source_layers():
 p=json.loads((ROOT/'config/runtime_v78_plan.json').read_text());d=dm.load(str(Path(p['content'])/p['hero_dmx']));meshes={e.name:e for e in d.elements if e.type=='DmeMesh'};parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts'];layers={}
 for label,name,part,ids in [('short','DetachedShort72','dota_cape',[0]),('long','PersonaCape60_Main','dota_cape',[1,2]),('ribbon','PersonaCape60_CollarBowTie','dota_shoulder',[4,8,9])]:
  mesh=meshes[name];state=mesh['currentState'];selected=np.array([i for c in parts[part]['components'] if c['component'] in ids for i in c['ids']]);pos=np.array(state['position$0'])*.0254;pi=np.array(state['position$0Indices']);tri=np.array([int(i) for fs in mesh['faceSets'] for i in fs['faces'] if i>=0]).reshape(-1,3);tri=pi[tri];tri=tri[np.isin(tri,selected).all(1)];layers[label]={'mesh':name,'selected':selected,'positions':pos,'faces':tri}
 return layers

def intersections(triangles,variables,point):
 uv=triangles[:,:,1:];a=uv[:,1]-uv[:,0];b=uv[:,2]-uv[:,0];q=point-uv[:,0];det=a[:,0]*b[:,1]-a[:,1]*b[:,0];valid=abs(det)>1e-11;det=np.where(valid,det,1);u=(q[:,0]*b[:,1]-q[:,1]*b[:,0])/det;v=(a[:,0]*q[:,1]-a[:,1]*q[:,0])/det;mask=valid&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001);out={}
 for k in np.flatnonzero(mask):
  weights=np.array([1-u[k]-v[k],u[k],v[k]]);coeff={}
  for i,w in zip(variables[k],weights):coeff[int(i)]=coeff.get(int(i),0)+float(w)
  x=float(weights@triangles[k,:,0]);key=(round(x,7),tuple(sorted((i,round(w,6)) for i,w in coeff.items())));out[key]=(x,coeff)
 return list(out.values())

def solve():
 layers=source_layers();layers['short']['positions'][:,2]-=.02;varpos=[];cost=[];edges=set();sample=[]
 for label,layer in layers.items():
  ids=layer['selected'];pos=layer['positions'];lookup={};mapping={};top=pos[ids,2].max()
  for i in ids:
   key=tuple(np.round(pos[i,1:],6))
   if key not in lookup:lookup[key]=len(varpos);varpos.append(pos[i].tolist());cost.append(25. if pos[i,2]>top-.018 else 1.)
   mapping[int(i)]=lookup[key]
  layer['variable_ids']={str(i):j for i,j in mapping.items()};layer['tri_variables']=np.array([[mapping[int(i)] for i in face] for face in layer['faces']]);layer['triangles']=pos[layer['faces']]
  for face in layer['tri_variables']:
   for a,b in zip(face,np.roll(face,1)):
    if a!=b:edges.add(tuple(sorted((int(a),int(b)))))
  sample.extend(pos[ids,1:].tolist());sample.extend(layer['triangles'].mean(1)[:,1:].tolist())
 sample.extend([[y,z] for y in np.arange(-.50,.501,.025) for z in np.arange(.20,.901,.025)]);points=np.unique(np.round(sample,5),axis=0);print('LAYER79 variables',len(varpos),'samples',len(points),flush=True)
 g,body,_,bodyfaces,_,frame=prepare(78);bodylimit=np.full(len(points),np.inf)
 from surface_match47 import match
 oldbody=next(x for x in Gltf(ROOT/'assets/compiled_review/v77_garments.gltf').primitives if x['material']=='invoker_kid_body' and len(x['positions'])>2000);mapping=match(oldbody,body);ids=json.loads((ROOT/'reports/upper_back78_analysis.json').read_text())['compiled_vertex_ids'];mask=np.zeros(len(oldbody['positions']),bool);mask[ids]=True;patch=mapping[oldbody['faces'][mask[oldbody['faces']].all(1)]]
 for clip,time in CLIPS:
  w=constrained_worlds(g,clip,time);a=frame@g.rest[g.names['spine_3']]@np.linalg.inv(w[g.names['spine_3']]);p=(a@np.c_[g.pose(body,w),np.ones(len(body['positions']))].T).T[:,:3];bodylimit=np.minimum(bodylimit,rear_depth(p[patch],np.c_[np.zeros(len(points)),points]))
 rows=[];cols=[];values=[];rhs=[]
 def add(coeff,b):
  k=len(rhs);rhs.append(float(b))
  for i,v in coeff.items():
   if abs(v)>1e-10:rows.append(k);cols.append(i);values.append(v)
 short=layers['short'];mapping=short['variable_ids'];first=next(iter(mapping));j0=mapping[first];p0=short['positions'][int(first)];slope=.15
 for key,j in mapping.items():
  p=short['positions'][int(key)];rhsplane=slope*(p[2]-p0[2])-(p[0]-p0[0]);add({j:1,j0:-1},rhsplane) if j!=j0 else None;add({j:-1,j0:1},-rhsplane) if j!=j0 else None
 ribbon_fit=np.load(ROOT/'reports/build79/layer_fit.npz');ribbon_offsets=dict(zip(ribbon_fit['ribbon_ids'],ribbon_fit['ribbon_offset_m']));fixed={layers['ribbon']['variable_ids'][str(i)]:float(v) for i,v in ribbon_offsets.items()}
 jr=next(iter(fixed));base_r=fixed[jr]
 for j,v in fixed.items():
  if j!=jr:add({j:1,jr:-1},v-base_r);add({j:-1,jr:1},base_r-v)
 longroots={j for i,j in layers['long']['variable_ids'].items() if layers['long']['positions'][int(i),2]>layers['long']['positions'][layers['long']['selected'],2].max()-.018}
 n=len(varpos);gap=.025;bodymargin=.008;contacts=0
 for k,point in enumerate(points):
  hits={label:intersections(layer['triangles'],layer['tri_variables'],point) for label,layer in layers.items()}
  if np.isfinite(bodylimit[k]):
   for hs in hits.values():
    for x,c in hs:add(c,bodylimit[k]-bodymargin-x)
  for inner,outer in [('short','long'),('long','ribbon'),('short','ribbon')]:
   for x,ci in hits[inner]:
    for y,co in hits[outer]:
     coeff=co.copy()
     for i,v in ci.items():coeff[i]=coeff.get(i,0)-v
     add(coeff,x-y-(gap if inner=='short' and outer=='long' else .01));contacts+=1
 # Absolute movement and edge variation provide a sparse minimum-change fit.
 for i in range(n):add({i:1,n+i:-1},0);add({i:-1,n+i:-1},0)
 edges=sorted(edges)
 for k,(i,j) in enumerate(edges):
  e=2*n+k;add({i:1,j:-1,e:-1},0);add({j:1,i:-1,e:-1},0)
 objective=np.r_[np.zeros(n),cost,np.full(len(edges),.4)];A=coo_matrix((values,(rows,cols)),shape=(len(rhs),len(objective))).tocsr();result=linprog(objective,A_ub=A,b_ub=rhs,bounds=[((fixed[i]-.08,fixed[i]) if i in fixed else ((-.05,.01) if i in longroots else (-.4,.3))) for i in range(n)]+[(0,None)]*(n+len(edges)),method='highs');assert result.success,result.message;delta=result.x[:n];print('LAYER79 LP solved constraints',contacts,'maxshiftcm',abs(delta).max()*100,flush=True)
 report={'source_build':78,'order_body_outward':['short','long','ribbon'],'minimum_goal_layer_gap_m':gap,'shirt_margin_m':bodymargin,'method':'L1 vertex movement + edge variation, top attachment movement weighted25x; Y/Z unchanged','variables':n,'constraint_rows':len(rhs),'interlayer_rows':contacts,'objective':float(result.fun),'flat_short_plane':{'slope_x_per_z':float(slope),'anchor_z_m':float(p0[2]+.02),'anchor_x_m':float(p0[0]+delta[j0])},'layers':{}}
 arrays={}
 for label,layer in layers.items():
  ids=layer['selected'];offset=np.array([delta[layer['variable_ids'][str(i)]] for i in ids]);arrays[label+'_ids']=ids;arrays[label+'_offset_m']=offset;report['layers'][label]={'mesh':layer['mesh'],'changed_vertices':int((abs(offset)>1e-7).sum()),'movement_abs_cm_p50_p95_max':np.quantile(abs(offset)*100,[.5,.95,1]).tolist(),'signed_offset_m':offset.tolist(),'source_vertex_ids':ids.tolist(),'upper_attachment_max_cm':float(abs(offset[layer['positions'][ids,2]>layer['positions'][ids,2].max()-.018]).max()*100)}
 out=ROOT/'reports/build80';out.mkdir(exist_ok=True);np.savez(out/'layer_fit.npz',**arrays);(out/'layer_fit.json').write_text(json.dumps(report,indent=2));return report
if __name__=='__main__':solve()
