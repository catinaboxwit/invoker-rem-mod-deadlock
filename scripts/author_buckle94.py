"""Restore the original dome at the accepted mounting rim; tuck leather only."""
import copy,hashlib,json,shutil
import numpy as np
from outfit91_common import *
from garments93_common import backbind
from buckle94_common import crossings,smooth

def author():
    old=loadplan(93);p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
    p.update(version='0.1.0-runtime-test.94-domed-buckle-natural-tuck',base='staging/v93_compiled',payload='staging/v94_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_buckle94'),game=str(sdk/'game/citadel_addons/invoker_rem_buckle94'),compiled_physics_preserve_build=93)
    content=Path(p['content']);shutil.copytree(Path(old['content']),content,dirs_exist_ok=True);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);out=ROOT/'reports/build94';out.mkdir(exist_ok=True)
    protected={}
    for build in (89,90,91,92,93):
        r=json.loads((ROOT/f'reports/v{build}_package_audit.json').read_text());path=Path(r['modsite_zip']);h=hashlib.sha256(path.read_bytes()).hexdigest();assert h==r['modsite_zip_sha256'];protected[str(path)]=h
    ctx=Context();d=dm.load(str(content/p['belt_dmx']));gold=data(d,mesh(d,'Gold_Buckle50'));ends=data(d,mesh(d,'Hanging_Leather_Ends51'));gp=pose(gold['positions'],gold['rows'],ctx.ref);ep=pose(ends['positions'],ends['rows'],ctx.ref)
    original=dm.load(str(next((ROOT/'reports/build60/original/dota_shoulder').glob('*.dmx'))));og=data(original,next(e for e in original.elements if e.type=='DmeMesh'));ids=map_original(gold,og);op=og['positions'][ids]*SCALE;depth=op[:,0]-op[:,0].min();original_depth=float(depth.max());assert np.ptp(gp[:,1:]-op[:,1:],axis=0).max()<2e-6
    # Undo only Build92's 6mm depth normalization. Rim, Y/Z, and skin stay93.
    rim=depth<1e-7;depth[rim]=0;target=gp.copy();target[:,0]+=depth*(1-.006/original_depth);assert np.array_equal(target[rim],gp[rim]);rows=copy.deepcopy(gold['rows'])
    replace_mesh(d,'Gold_Buckle50',backbind(target,rows,ctx.ref),rows,gold['faces'],gold['uv'],p['buckle_material'])
    # The original thick end shell consists of corresponding outer/inner halves.
    # Translate each pair together into a smooth entry under the existing rim.
    # Keeping the overlap on the same waist paint gives constant relative shape.
    assert len(ep)%2==0;N=len(ep)//2;mid=(ep[:N]+ep[N:])/2;assert np.linalg.norm(ep[:N]-ep[N:],axis=1).max()<.0042
    center=(gp[:,1:].min(0)+gp[:,1:].max(0))/2;radius=float(np.ptp(gp[:,1],axis=0)/2);distance=np.linalg.norm(mid[:,1:]-center,axis=1);blend=smooth((radius+.032-distance)/.025)
    rear_plane=float(target[:,0].min()-.002);need=np.maximum(0,np.maximum(ep[:N,0],ep[N:,0])-rear_plane);offset=need*blend;endtarget=ep.copy();endtarget[:,0]-=np.r_[offset,offset];endrows=copy.deepcopy(ends['rows']);waist={'pelvis':.4,'spine_0':.6}
    # Include every face entering the buckle's projected bounding region, plus
    # one adjacency ring, in the common transform. Fade only outside that region.
    lo=gp[:,1:].min(0)-.009;hi=gp[:,1:].max(0)+.009;tri=ep[ends['faces']][:,:,1:];near=(tri.min(1)<=hi).all(1)&(tri.max(1)>=lo).all(1);locked=set(np.unique(ends['faces'][near]).tolist())
    # One ring only; do not propagate the lock down the hanging tail.
    locked0=set(np.unique(ends['faces'][near]).tolist());locked=set(locked0)
    for face in ends['faces']:
        if any(int(i) in locked0 for i in face):locked.update(map(int,face))
    for i in range(N):
        if i in locked or i+N in locked:locked.update((i,i+N))
    for i in locked:endrows[i]=waist.copy()
    # Leg-heavy lower paint can lift the hanging tip through the buckle in a
    # dash. Keep the largest tested amount of that existing fold response with
    # a safety reduction, while preserving every point in the reference pose.
    goldbind=backbind(target,rows,ctx.ref);goldposes=[pose(goldbind,rows,s['deltas']) for s in ctx.bank];trials=[]
    def trial(amount):
        rr=[waist.copy() if i in locked else mix([waist,r],[1-amount,amount]) for i,r in enumerate(ends['rows'])];pp=backbind(endtarget,rr,ctx.ref);failures=[]
        for s,goldpose in zip(ctx.bank,goldposes):
            hit=crossings(goldpose,gold['faces'],pose(pp,rr,s['deltas']),ends['faces'])
            if hit:failures.append({'clip':s['clip'],'time':s['time'],'crossings':len(hit)})
        trials.append({'original_fold_influence':amount,'failed_pose_count':len(failures)});print('TUCK94 source trial',amount,'failed poses',len(failures),flush=True);return pp,rr,failures
    for amount in (.65,.45,.25,0.):
        endpoint,endrows,failures=trial(amount)
        if not failures:break
    assert not failures
    if amount>0:
        amount*=.8;endpoint,endrows,failures=trial(amount);assert not failures
    replace_mesh(d,'Hanging_Leather_Ends51',endpoint,endrows,ends['faces'],ends['uv'],p['cape_material']);d.write(str(content/p['belt_dmx']),'binary',9)
    before=crossings(gp,gold['faces'],ep,ends['faces']);dome_only=crossings(target,gold['faces'],ep,ends['faces']);after=crossings(target,gold['faces'],endtarget,ends['faces']);assert not after,after
    report={'base_build':93,'protected_archives':protected,'original_dome_depth_m':original_depth,'previous_normalized_dome_depth_m':.006,'buckle_original_vertex_ids':ids.tolist(),'buckle_depth_additions_m':(target[:,0]-gp[:,0]).tolist(),'buckle_rim_vertex_ids':np.flatnonzero(rim).tolist(),'buckle_rim_unchanged':True,'buckle_yz_unchanged':True,'buckle_weights_unchanged':True,'buckle_reference_positions':target.tolist(),'gold_material_unchanged93':True,'folded_end_reference_positions':endtarget.tolist(),'folded_end_shift_m':np.r_[offset,offset].tolist(),'folded_end_locked_vertices':sorted(locked),'folded_end_final_rows':endrows,'folded_end_original_fold_influence':amount,'source_pose_trials':trials,'source_checked_poses':len(ctx.bank),'folded_end_max_tuck_m':float(offset.max()),'folded_end_pair_thickness_preserved':True,'folded_end_uv_topology_preserved':True,'buckle_rear_separation_plane_m':rear_plane,'source_intersections93':len(before),'source_intersections_dome_only':len(dome_only),'source_intersections94':len(after),'new_physics_controls_or_guards':0,'native_game_executed':False}
    (ROOT/'config/runtime_v94_plan.json').write_text(json.dumps(p,indent=2));(out/'authoring.json').write_text(json.dumps(report,indent=2));print('AUTHORED94 dome mm',original_depth*1000,'max tuck mm',offset.max()*1000,'crossings',len(before),len(dome_only),'->',len(after),'waist vertices',len(locked),flush=True)
if __name__=='__main__':author()
