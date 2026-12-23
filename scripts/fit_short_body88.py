"""Fit only short-strand body guards to current rest-pose shirt triangles."""
import json
import numpy as np
from runtime_common import ROOT
from measure_rear_clearance76 import prepare

def clipped(poly, axis, edge, lower):
 out=[]
 for a,b in zip(poly,np.roll(poly,1,axis=0)):
  ia=a[axis]>=edge if lower else a[axis]<=edge
  ib=b[axis]>=edge if lower else b[axis]<=edge
  if ia!=ib:out.append(a+(b-a)*(edge-b[axis])/(a[axis]-b[axis]))
  if ia:out.append(a)
 return np.array(out)

def fit():
 g,body,cape,faces,regions,frame=prepare(87)
 bp=(frame@np.c_[body['positions'],np.ones(len(body['positions']))].T).T[:,:3]
 tri=bp[faces];records=[]
 for y in np.arange(-.275,.275,.025):
  for z in np.arange(.43,.67,.04):
   hi=np.array([y+.025,z+.04]);lo=np.array([y,z])
   subset=tri[(tri[:,:,1:].max(1)>=lo).all(1)&(tri[:,:,1:].min(1)<=hi).all(1)]
   vertices=[]
   for t in subset:
    poly=t
    for axis,edge,lower in ((1,y,True),(1,y+.025,False),(2,z,True),(2,z+.04,False)):
     if len(poly):poly=clipped(poly,axis,edge,lower)
    if len(poly):vertices.extend(poly)
   if not vertices:continue
   # Exact per-cell rear envelope of the current shirt, plus 2 mm clearance.
   rear=float(np.min(np.array(vertices)[:,0]))-.002;front=.1
   center=np.array([(rear+front)/2,y+.0125,z+.02]);half=np.array([(front-rear)/2,.0125,.02])
   records.append({'center_m':center.tolist(),'half_size_m':half.tolist(),'rear_m':rear,'shirt_margin_m':.002})
 return records

if __name__=='__main__':
 records=fit();out=ROOT/'reports/build88';out.mkdir(exist_ok=True);(out/'short_body_fit.json').write_text(json.dumps(records,indent=2));geo=json.loads((ROOT/'reports/build87/layer_relationship/guard_geometry.json').read_text());buried=[]
 for c in geo['capsules']:
  if c['kind']!='short_long_separator':continue
  a,b=np.array(c['native_endpoints_m']);pts=np.array([a+(b-a)*t for t in np.linspace(0,1,9)]);inside=np.zeros(9,bool)
  for r in records:inside|=(abs(pts-np.array(r['center_m']))<np.array(r['half_size_m'])).all(1)
  if inside.any():buried.append({'guard':c['index'],'samples':int(inside.sum())})
 print('Fitted short body boxes',len(records),'separator centerlines inside short body boxes',buried)
