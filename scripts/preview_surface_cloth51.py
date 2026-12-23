"""Offline PBD preview using the compiled cape rods/masses and body guards.

This is deliberately not represented as Valve's native cloth solver.
"""
import numpy as np
from scipy.spatial.transform import Rotation as R
from garment_frames47 import bind_world,native_pose_bank

def simulate(g,skeleton,fe,world,seconds=1.5):
    
    import json
    from pathlib import Path
    from cape_goal51 import apply_goals
    frame=json.loads((Path(__file__).resolve().parents[1]/'config/v49_cape_frame.json').read_text())['frames'];world=apply_goals(g,skeleton,world,frame)
    native=native_pose_bank(g,skeleton,world);names=skeleton['m_boneName'];ctrl=fe['m_CtrlName'];ids=[i for i,n in enumerate(ctrl) if n.startswith('iv_cape_surface49_')];modelids=[names.index(ctrl[i]) for i in ids];index={i:j for j,i in enumerate(ids)};goal=native[modelids,:3,3].copy();pos=goal.copy();velocity=np.zeros_like(pos);mass=np.array(fe['m_NodeInvMasses'])[ids];dynamic=mass>0;masks=np.array([fe['m_TreeCollisionMasks'][i-fe['m_nStaticNodes']] if i>=fe['m_nStaticNodes'] else 0 for i in ids]);collidable=(masks&12)!=0;limits=np.array([next((r['flMaxDist']*.0254 for r in fe['m_AnimStrayRadii'] if r['nNode']==[i,i]),0.) for i in ids]);pull=1-np.power(1-np.clip([fe['m_NodeIntegrator'][i]['flAnimationVertexAttraction'] for i in ids],0,.99),.025);radius=np.array([fe['m_NodeCollisionRadii'][i-fe['m_nStaticNodes']] if i>=fe['m_nStaticNodes'] else 0. for i in ids])*.0254;rods=[]
    for r in fe['m_Rods']:
        a,b=r['nNode']
        if a in index and b in index:rods.append((index[a],index[b],r['flMinDist']*.0254,r['flMaxDist']*.0254))
    batches=[];used=[]
    for row in rods:
        for batch,touched in zip(batches,used):
            if row[0] not in touched and row[1] not in touched:batch.append(row);touched.update(row[:2]);break
        else:batches.append([row]);used.append(set(row[:2]))
    batches=[np.array(batch) for batch in batches];capsules=[];boxes=[]
    for row in fe['m_TaperedCapsuleRigids']:
        if not row['nCollisionMask']&12:continue
        parent=native[names.index(ctrl[row['nNode']])];s=np.array(row['vSphere']);a=(parent@np.r_[s[0,:3]*.0254,1.])[:3];b=(parent@np.r_[s[1,:3]*.0254,1.])[:3];capsules.append((a,b,s[0,3]*.0254,s[1,3]*.0254,row['nCollisionMask']))
    for row in fe['m_SphereRigids']:
        if not row['nCollisionMask']&12:continue
        parent=native[names.index(ctrl[row['nNode']])];s=np.array(row['vSphere']);center=(parent@np.r_[s[:3]*.0254,1.])[:3];capsules.append((center,center,s[3]*.0254,s[3]*.0254,row['nCollisionMask']))
    for row in fe['m_BoxRigids']:
        if not row['nCollisionMask']&12:continue
        parent=native[names.index(ctrl[row['nNode']])];t=np.array(row['tmFrame2']);local=np.eye(4);local[:3,:3]=R.from_quat(t[4:]).as_matrix();local[:3,3]=t[:3]*.0254;frame=parent@local;boxes.append((frame,np.array(row['vSize'])*.0254,row['nCollisionMask']))
    def collide():
        for a,b,r0,r1,mask in capsules:
            ab=b-a;t=np.clip((pos-a)@ab/max(np.dot(ab,ab),1e-12),0,1);center=a+t[:,None]*ab;d=pos-center;length=np.linalg.norm(d,axis=1);extent=r0+(r1-r0)*t+radius;inside=((masks&mask)!=0)&(length<extent);pos[inside]=center[inside]+d[inside]*np.divide(extent[inside],np.maximum(length[inside],1e-8))[:,None]
        for frame,size,mask in boxes:
            q=(pos-frame[:3,3])@frame[:3,:3];extent=size[None,:]+radius[:,None];inside=((masks&mask)!=0)&np.all(abs(q)<extent,axis=1);rows=np.flatnonzero(inside)
            if len(rows):
                axis=np.argmin(extent[rows]-abs(q[rows]),axis=1);q[rows,axis]=np.where(q[rows,axis]>=0,1.,-1.)*extent[rows,axis];pos[rows]=q[rows]@frame[:3,:3].T+frame[:3,3]
    dt=1/60
    for step in range(round(seconds/dt)):
        old=pos.copy();velocity*=np.exp(-8*dt);velocity[dynamic,2]-=9.144*dt;pos[dynamic]+=velocity[dynamic]*dt;pos[~dynamic]=goal[~dynamic]
        for iteration in range(40):
            for batch in batches:
                a=batch[:,0].astype(int);b=batch[:,1].astype(int);d=pos[b]-pos[a];length=np.linalg.norm(d,axis=1);target=np.clip(length,batch[:,2],batch[:,3]);change=d*np.divide(length-target,np.maximum(length,1e-9))[:,None];weight=np.divide(mass[a],mass[a]+mass[b],out=np.zeros(len(a)),where=mass[a]+mass[b]>0);pos[a]+=change*weight[:,None];pos[b]-=change*(1-weight)[:,None]
            # Soft attraction and the native maximum distance from animation.
            pos[dynamic]+=(goal[dynamic]-pos[dynamic])*pull[dynamic,None]
            delta=pos-goal;length=np.linalg.norm(delta,axis=1);too=dynamic&(limits>0)&(length>limits);pos[too]=goal[too]+delta[too]*(limits[too]/length[too])[:,None];collide();pos[~dynamic]=goal[~dynamic]
        velocity=(pos-old)/dt
    result=native.copy();restpos=goal
    def basis(points,row):
        x=points[index[row['nNodeX1']]]-points[index[row['nNodeX0']]];y=points[index[row['nNodeY1']]]-points[index[row['nNodeY0']]];x/=max(np.linalg.norm(x),1e-9);y-=x*np.dot(x,y);y/=max(np.linalg.norm(y),1e-9);return np.column_stack((x,y,np.cross(x,y)))
    bases={r['nNode']:r for r in fe['m_NodeBases'] if r['nNode'] in index}
    for local,i in enumerate(ids):
        model=modelids[local];result[model,:3,3]=pos[local]
        if i in bases:
            row=bases[i];result[model,:3,:3]=basis(pos,row)@basis(restpos,row).T@native[model,:3,:3]
    rest=bind_world(skeleton);root=names.index('root_motion');a=rest[root]@np.linalg.inv(g.rest[g.names['root_motion']]);out=world.copy()
    for model in modelids:out[g.names[names[model]]]=np.linalg.inv(a)@result[model]@np.linalg.inv(rest[model])@a@g.rest[g.names[names[model]]]
    return out,{'solver':'offline PBD approximation, not native Rubikon','steps':round(seconds/dt),'distance_rods':len(rods),'surface_points':len(ids),'dynamic_points':int(dynamic.sum()),'body_colliding_points':int(collidable.sum()),'cape_only_capsules':len(capsules),'cape_only_boxes':len(boxes),'max_point_displacement_m':float(np.linalg.norm(pos-goal,axis=1).max()),'finite':bool(np.isfinite(out).all())}


def settle(g,skeleton,fe,world,seconds=1.5):
    # Keyed by exact compiled buffers, physics, goals and evaluator code.
    # Atomic replacement allows independent inspection tools to share results.
    import hashlib,json,uuid,os
    from pathlib import Path
    root=Path(__file__).resolve().parents[1];h=hashlib.sha256(Path(__file__).read_bytes())
    for b in g.buffers:h.update(b)
    h.update(json.dumps(fe,sort_keys=True).encode());h.update(np.asarray(world).tobytes());h.update(str(seconds).encode());h.update((root/'scripts/cape_goal51.py').read_bytes());h.update((root/'config/v51_layers.json').read_bytes());directory=root/'reports/cloth_cache51';directory.mkdir(exist_ok=True);path=directory/(h.hexdigest()+'.npz')
    if path.exists():
        with np.load(path,allow_pickle=False) as saved:return saved['world'],json.loads(str(saved['info']))
    out,info=simulate(g,skeleton,fe,world,seconds);temp=directory/(uuid.uuid4().hex+'.npz');np.savez_compressed(temp,world=out,info=json.dumps(info));os.replace(temp,path);return out,info
