"""Constrain rear-shirt release by the accepted belt's 24-pose contacts."""
import sys,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.append('C:/Users/catin/AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.local/lib/python3.13/site-packages')
from cloth_pose46 import Gltf
from surface_match47 import match
from triangle_contacts49 import crossing_pairs
from scipy.spatial import cKDTree
g=Gltf(ROOT/'assets/compiled_review/v56_garments.gltf');endg=Gltf(ROOT/'assets/compiled_review/v57_garments.gltf');ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');cg=Gltf(ROOT/'assets/compiled_review/v44_review_book.gltf');body=g.primitives[0];endbody=endg.primitives[0];mapping=match(body,endbody);toold={g.nodes[j]['name']:i for i,j in enumerate(body['joints'])};endids=np.array([[toold[endg.nodes[endbody['joints'][int(j)]]['name']] for j in row] for row in endbody['ids'][mapping]]);endws=endbody['weights'][mapping];oldids=body['ids'];oldws=body['weights'];nj=len(body['joints']);N=len(body['positions']);dense0=np.zeros((N,nj));dense1=np.zeros_like(dense0)
for k in range(4):np.add.at(dense0,(np.arange(N),oldids[:,k]),oldws[:,k]);np.add.at(dense1,(np.arange(N),endids[:,k]),endws[:,k])
world0=g.worlds('weapon_stand_idle',0);target=g.pose(body,world0);height=json.loads((ROOT/'config/v50_separate_belt.json').read_text())['reference_waist_height_m'];distance=abs(target[:,1]-height);oldamount=np.clip((distance-.035)/.05,0,1);above=target[:,1]>=height;refmap=match(ref.primitives[0],body);cmps=json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text());valid=np.zeros(N,bool);valid[refmap[np.r_[cmps[0]['ids'],cmps[1]['ids']]]]=True;bodyfaces=body['faces'][valid[body['faces']].all(1)];leather=g.primitives[-2]
def mats(w):return np.array([w[j]@ib for j,ib in zip(body['joints'],body['bind'])])
standm=mats(world0);beltposes=[]
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','ability_stand_cast','out_of_combat_stand_idle'):
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in np.linspace(0,end,3):
  w=g.worlds(clip,t);lp=g.pose(leather,w);beltposes.append((clip,float(t),mats(w),lp,BVHTree.FromPolygons(lp.tolist(),leather['faces'].tolist(),all_triangles=True)))
cp=next(p for p in cg.primitives if p['material']=='invoker_kid_cape');rc=next(p for p in ref.primitives if p['material']=='invoker_kid_cape');lab=np.full(len(rc['positions']),-1)
for ci,c in enumerate(json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())):lab[c['ids']]=ci
_,ix=cKDTree(np.c_[rc['positions']*.1,rc['uv']*10]).query(np.c_[cp['positions']*.1,cp['uv']*10]);cf=cp['faces'][np.isin(lab[ix[cp['faces']]],[3,4]).all(1)&(cp['positions'][cp['faces'],1].max(1)<.77)];capeposes=[]
for clip,t in [('shoot_idle',0),('weapon_run_s',.15),('weapon_run_s',.45),('weapon_run_n',.3),('weapon_run_w',.45),('weapon_crouch_run_n',.45)]:
 w=g.worlds(clip,t);cw=cg.rest.copy()
 for name,i in cg.names.items():
  if name in g.names:cw[i]=w[g.names[name]]
 pts=cg.pose(cp,cw);capeposes.append((clip,t,mats(w),pts,BVHTree.FromPolygons(pts.tolist(),cf.tolist(),all_triangles=True)))
def evaluate(band,top,bottom):
 amount=np.clip((distance-band)/.05,0,1)*np.where(above,top,bottom);alpha=np.divide(amount,oldamount,out=np.zeros_like(amount),where=oldamount>1e-7);alpha=np.clip(alpha,0,1);weights=dense0+(dense1-dense0)*alpha[:,None];ids=np.argsort(weights,axis=1)[:,-4:][:,::-1];ws=np.take_along_axis(weights,ids,axis=1);ws/=ws.sum(1)[:,None];sm=np.einsum('vi,vijk->vjk',ws,standm[ids]);rest=(np.linalg.inv(sm)@np.c_[target,np.ones(N)][:,:,None])[:,:3,0]
 def pose(mm):return np.einsum('vij,vj->vi',np.einsum('vi,vijk->vjk',ws,mm[ids]),np.c_[rest,np.ones(N)])[:,:3]
 belt=0;perpose=[]
 for clip,t,mm,lp,lt in beltposes:
  pts=pose(mm);bt=BVHTree.FromPolygons(pts.tolist(),bodyfaces.tolist(),all_triangles=True);hits=crossing_pairs(pts,bodyfaces,lp,leather['faces'],bt.overlap(lt));n=len({j for i,j in hits});belt+=n;perpose.append(n)
 cape=0
 for clip,t,mm,cpnts,ct in capeposes:
  pts=pose(mm);bt=BVHTree.FromPolygons(pts.tolist(),bodyfaces.tolist(),all_triangles=True);hits=crossing_pairs(cpnts,cf,pts,bodyfaces,ct.overlap(bt));cape+=len({i for i,j in hits})
 return {'band':band,'top_gain':top,'bottom_gain':bottom,'belt_crossings':belt,'cape_crossings_selected_poses':cape,'belt_per_pose':perpose}
baseline=evaluate(.035,0,0);rows=[baseline];print('BASELINE',baseline,flush=True)
for band in (.035,.05,.065,.08):
 for top,bottom in ((1,0),(0,1),(1,1),(.5,1),(1,.5),(.5,.5)):
  r=evaluate(band,top,bottom);rows.append(r);print('TRIAL',r,flush=True)
valid=[r for r in rows[1:] if r['belt_crossings']<=baseline['belt_crossings'] and r['cape_crossings_selected_poses']<baseline['cape_crossings_selected_poses']];best=min(valid,key=lambda r:(r['cape_crossings_selected_poses'],r['belt_crossings'])) if valid else None;report={'baseline':baseline,'trials':rows,'best':best,'native_cloth_simulated':False};(ROOT/'reports/v57_release_tuning.json').write_text(json.dumps(report,indent=2));print('BEST',best,flush=True)
