"""Offline ribbon-chain PBD with compiled rods/guards; not native Rubikon."""
import numpy as np
from garment_frames47 import bind_world,native_pose_bank
from preview_surface_cloth51 import settle

def project(g,sk,fe,world,seconds=1.):
 out,info=settle(g,sk,fe,world);native=native_pose_bank(g,sk,out);rest=bind_world(sk);names=sk['m_boneName'];ctrl=fe['m_CtrlName'];static=fe['m_nStaticNodes'];count=fe['m_nNodeCount'];bow=[i for i,n in enumerate(ctrl) if 'iv_cloth_dota_bow_rear_' in n];idx={j:i for i,j in enumerate(bow)};goal=[]
 for i in bow:
  n=ctrl[i];bone=n[3:].rsplit('_',1)[0] if n.startswith('$cc') else n;mi=names.index(bone);pt=np.array(fe['m_InitPose'][i][:3])*.0254;goal.append((native[mi]@np.linalg.inv(rest[mi])@np.r_[pt,1])[:3])
 goal=np.array(goal);pos=goal.copy();mass=np.array(fe['m_NodeInvMasses'])[bow];dyn=mass>0;vel=np.zeros_like(pos);radius=np.array([fe['m_NodeCollisionRadii'][i-static] if i>=static else 0 for i in bow])*.0254;masks=np.array([fe['m_TreeCollisionMasks'][i-static] if i>=static else 0 for i in bow]);limits=np.array([next((r['flMaxDist']*.0254 for r in fe['m_AnimStrayRadii'] if r['nNode']==[i,i]),0) for i in bow]);rods=[(idx[r['nNode'][0]],idx[r['nNode'][1]],r['flMinDist']*.0254,r['flMaxDist']*.0254) for r in fe['m_Rods'] if all(i in idx for i in r['nNode'])];guards=[]
 for r in fe['m_SphereRigids']:
  if not r['nCollisionMask']&int(np.bitwise_or.reduce(masks)):continue
  parent=native[names.index(ctrl[r['nNode']])];s=np.array(r['vSphere']);guards.append(((parent@np.r_[s[:3]*.0254,1])[:3],s[3]*.0254,r['nCollisionMask']))
 dt=1/60
 for step in range(round(seconds/dt)):
  last=pos.copy();vel*=np.exp(-7*dt);vel[dyn,2]-=9.144*dt;pos[dyn]+=vel[dyn]*dt
  for _ in range(20):
   for aa,bb,lo,hi in rods:
    delta=pos[bb]-pos[aa];length=np.linalg.norm(delta);den=mass[aa]+mass[bb]
    if den and length>1e-9:
     correction=delta*(length-np.clip(length,lo,hi))/length;pos[aa]+=correction*mass[aa]/den;pos[bb]-=correction*mass[bb]/den
   pos[dyn]+=(goal[dyn]-pos[dyn])*.025;delta=pos-goal;length=np.linalg.norm(delta,axis=1);over=dyn&(limits>0)&(length>limits);pos[over]=goal[over]+delta[over]*(limits[over]/length[over])[:,None]
   for center,r,mask in guards:
    delta=pos-center;length=np.linalg.norm(delta,axis=1);inside=dyn&((masks&mask)!=0)&(length<r+radius);pos[inside]=center+delta[inside]*((r+radius[inside])/np.maximum(length[inside],1e-9))[:,None]
   pos[~dyn]=goal[~dyn]
  vel=(pos-last)/dt
 result=native.copy()
 def basis(points,row):
  x=points[idx[row['nNodeX1']]]-points[idx[row['nNodeX0']]];y=points[idx[row['nNodeY1']]]-points[idx[row['nNodeY0']]];x/=max(np.linalg.norm(x),1e-9);y-=x*np.dot(x,y);y/=max(np.linalg.norm(y),1e-9);return np.column_stack((x,y,np.cross(x,y)))
 for row in fe['m_NodeBases']:
  nodes=[row[k] for k in ('nNode','nNodeX0','nNodeX1','nNodeY0','nNodeY1')]
  if not all(i in idx for i in nodes) or ctrl[nodes[0]] not in names:continue
  mi=names.index(ctrl[nodes[0]]);result[mi,:3,:3]=basis(pos,row)@basis(goal,row).T@native[mi,:3,:3];result[mi,:3,3]=pos[idx[nodes[0]]]
 root=names.index('root_motion');a=rest[root]@np.linalg.inv(g.rest[g.names['root_motion']])
 for name in ('iv_cloth_dota_bow_rear_0','iv_cloth_dota_bow_rear_1','iv_cloth_dota_bow_rear_2'):
  mi=names.index(name);out[g.names[name]]=np.linalg.inv(a)@result[mi]@np.linalg.inv(rest[mi])@a@g.rest[g.names[name]]
 assert np.isfinite(out).all();info.update(ribbon_solver='offline PBD approximation; sphere guards and local chain rods, not native execution',ribbon_rods=len(rods),ribbon_guards=len(guards),ribbon_max_displacement_m=float(np.linalg.norm(pos-goal,axis=1).max()));return out,info
