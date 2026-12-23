"""Compare conservative, seam-welded skin-weight gradients on compiled clothing."""
import copy,json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix,diags
from cloth_pose46 import Gltf,edge_stats
ROOT=Path(__file__).resolve().parents[1]
g=Gltf(ROOT/'assets/compiled_review/v42_open_book.gltf')
clips=[('weapon_run_s',.23),('weapon_run_s',.38),('weapon_crouch_run_n',.23),('dash_ground',1.25),('ability_stand_cast',.4),('melee_quick_1',.24),('weapon_stand_idle',0),('out_of_combat_stand_idle',0),('double_jump',.4),('weapon_run_n',.3)]
poses=[g.worlds(c,t) for c,t in clips]
anatomical={'pelvis','spine_0','spine_1','spine_2','spine_3'}|{f'{n}_{s}' for n in ('clavicle','arm_upper','arm_lower','leg_upper','leg_lower') for s in ('L','R')}

def soften(p,steps,alpha):
    count=len(p['positions']);bonecount=len(p['joints']);names=[g.nodes[n].get('name','') for n in p['joints']];dense=np.zeros((count,bonecount))
    for k in range(4):np.add.at(dense,(np.arange(count),p['ids'][:,k]),p['weights'][:,k])
    source=dense.copy();eligible=np.sum(dense[:,[i for i,n in enumerate(names) if n in anatomical]],axis=1)>.9999
    # Weld coincident geometric seams when building the paint neighborhood;
    # keep the actual mesh/UV vertices separate and untouched.
    _,weld=np.unique(np.round(p['positions'],6),axis=0,return_inverse=True);nw=int(weld.max())+1;faces=weld[p['faces']];edges=np.unique(np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[0,2]]],axis=1),axis=0);edges=edges[edges[:,0]!=edges[:,1]];matrix=coo_matrix((np.ones(2*len(edges)),(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(nw,nw)).tocsr();matrix=diags(1/np.maximum(np.asarray(matrix.sum(axis=1)).ravel(),1))@matrix;counts=np.bincount(weld)
    for _ in range(steps):
        grouped=np.zeros((nw,bonecount));np.add.at(grouped,weld,dense);grouped/=counts[:,None];average=(matrix@grouped)[weld];dense[eligible]=(1-alpha)*dense[eligible]+alpha*average[eligible]
        # No new face/finger/cloth/foot influence is permitted at a boundary.
        dense[:,[i for i,n in enumerate(names) if n not in anatomical]]=source[:,[i for i,n in enumerate(names) if n not in anatomical]]
        norm=dense.sum(axis=1);dense/=norm[:,None]
    delta=dense-source;l1=np.sum(abs(delta),axis=1);blend=np.minimum(1,.60/np.maximum(l1,1e-10));dense=source+delta*blend[:,None]
    ids=np.argsort(-dense,axis=1)[:,:4];weights=np.take_along_axis(dense,ids,axis=1);weights/=weights.sum(axis=1)[:,None];out=copy.copy(p);out['ids']=ids;out['weights']=weights
    return out,{'changed_vertices':int(np.sum(np.max(abs(dense-source),axis=1)>1e-5)),'max_weight_L1_change':float(np.sum(abs(dense-source),axis=1).max())}

results=[];candidate_files=[]
for steps,alpha in [(0,0),(1,.35),(2,.35),(3,.4),(5,.45),(8,.5)]:
    rows=[];arrays={};moved=0.;changes={}
    for index,p in enumerate(g.primitives):
        if p['material'] not in ('invoker_kid_body','invoker_kid_sleeves','invoker_kid_cape'):continue
        new,change=soften(p,steps,alpha);changes[p['material']]=change;arrays[f'ids_{index}']=new['ids'];arrays[f'weights_{index}']=new['weights']
        for (clip,time),world in zip(clips,poses):
            before=g.pose(p,world);after=g.pose(new,world);moved=max(moved,float(np.max(np.linalg.norm(after-before,axis=1))));stats=edge_stats(p,after);rows.append({'material':p['material'],'clip':clip,'time':time,'p99':stats['p99'],'p95':stats['p95'],'p01':stats['p01'],'bad_edges':stats['above_1_3']+stats['below_0_7']})
    tag=f'{steps}_{int(alpha*100)}';path=ROOT/f'reports/v46_weight_trial_{tag}.npz';np.savez_compressed(path,**arrays);summary={'steps':steps,'alpha':alpha,'weights_file':str(path.relative_to(ROOT)),'mean_p99':float(np.mean([r['p99'] for r in rows])),'mean_p95':float(np.mean([r['p95'] for r in rows])),'bad_edges':sum(r['bad_edges'] for r in rows),'max_surface_change_m':moved,'changes':changes,'poses':rows};results.append(summary);print('TRIAL',tag,'mean_p99',summary['mean_p99'],'bad_edges',summary['bad_edges'],'move',moved,flush=True)
(ROOT/'reports/v46_weight_trials.json').write_text(json.dumps(results,indent=2))
