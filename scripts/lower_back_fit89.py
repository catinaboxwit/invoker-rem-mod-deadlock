"""Baked lower-shirt/belt clearance; unchanged cape, weights and simulation."""
import copy,json
import numpy as np
from runtime_common import ROOT
from measure_rear_clearance76 import prepare,rear_depth
from cape_support75 import constrained_worlds
from back_pocket78 import smooth
from patch_kv5_numbers53 import decode_numbers
from kv3_resource_writer import blocks

def weight(points,support=None):
    p=np.asarray(points)
    # Native +X is inward. Blend into the accepted upper pocket and keep the
    # front, flanks, hips/legs, buckle and hanging belt ends outside this edit.
    w=smooth((-p[:,0]-.075)/.065)*smooth((p[:,2]-.365)/.065)*(1-smooth((p[:,2]-.605)/.09))*(1-smooth((abs(p[:,1])-.12)/.105))
    if support is not None:w*=smooth((np.asarray(support)-.5)/.4)
    return w

def deform(points,depth,support=None):
    p=np.array(points,copy=True);p[:,0]+=depth*weight(points,support);return p

def analyze():
    out=ROOT/'reports/build89';out.mkdir(exist_ok=True)
    g,body,cape,bodyfaces,regions,frame=prepare(88)
    belt=next(p for p in g.primitives if p['material']=='invoker_kid_body' and len(p['positions'])<2000)
    parts=[body,belt];natives=[];supports=[];patchfaces=[]
    for p in parts:
        native=(frame@np.c_[p['positions'],np.ones(len(p['positions']))].T).T[:,:3];natives.append(native)
        torso=np.array([g.nodes[j]['name'] in ('pelvis','spine_0','spine_1','spine_2','spine_3','neck_0') for j in p['joints']]);support=(torso[p['ids']]*p['weights']).sum(1);supports.append(support)
        patch=(support>.8)&(native[:,0]<-.075)&(native[:,2]>.36)&(native[:,2]<.70)&(abs(native[:,1])<.23)
        patchfaces.append(p['faces'][patch[p['faces']].all(1)])
    shortfaces=cape['faces'][regions['short']];bank=[]
    for clip in ('weapon_stand_idle','weapon_run_s','weapon_run_n','weapon_run_e','weapon_run_w','weapon_crouch_idle','ability_stand_cast','melee_quick_1','out_of_combat_stand_idle'):
        end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
        for time in np.linspace(0,end,3):
            world=constrained_worlds(g,clip,time);alignment=frame@g.rest[g.names['spine_3']]@np.linalg.inv(world[g.names['spine_3']])
            cp=(alignment@np.c_[g.pose(cape,world),np.ones(len(cape['positions']))].T).T[:,:3];samples=np.r_[cp[np.unique(shortfaces)],cp[shortfaces].mean(1)];bank.append((clip,float(time),world,alignment,samples))
    trials=[]
    for depth in (0,.015,.025,.035,.045):
        candidates=[]
        for part,native,support in zip(parts,natives,supports):
            q=copy.copy(part);target=deform(native,depth,support);q['positions']=(np.linalg.inv(frame)@np.c_[target,np.ones(len(target))].T).T[:,:3];candidates.append(q)
        rows=[]
        for clip,time,world,alignment,samples in bank:
            row={'clip':clip,'time':time}
            for label,part,faces in zip(('shirt','belt'),candidates,patchfaces):
                bp=(alignment@np.c_[g.pose(part,world),np.ones(len(part['positions']))].T).T[:,:3];d=rear_depth(bp[faces],samples);hit=np.isfinite(d);gap=d[hit]-samples[hit,0]
                row[label]={'covered':int(hit.sum()),'penetrating_samples':int((gap<0).sum()),'minimum_cm':float(gap.min()*100) if hit.any() else None}
            rows.append(row)
        trial={'depth_cm':depth*100,'rows':rows,'penetrating_samples':sum(r[k]['penetrating_samples'] for r in rows for k in ('shirt','belt')),'minimum_cm':min(r[k]['minimum_cm'] for r in rows for k in ('shirt','belt') if r[k]['minimum_cm'] is not None)}
        trials.append(trial);print('RECESS trial',trial['depth_cm'],'cm:',trial['penetrating_samples'],'ray overlaps, minimum',trial['minimum_cm'],flush=True)
    performance=[]
    for build in (75,87,88):
        f=decode_numbers(dict(blocks((ROOT/f'staging/v{build}_compiled/models/heroes_wip/familiar/familiar_wip.vmdl_c').read_bytes())[1])[b'PHYS'])['m_pFeModel'];s=f['m_nStaticNodes'];n=f['m_nFirstPositionDrivenNode']-s;m=f['m_TreeCollisionMasks'][:n];rigids=f['m_BoxRigids']+f['m_TaperedCapsuleRigids']+f['m_SphereRigids']
        performance.append({'build':build,'nodes':f['m_nNodeCount'],'dynamic_points':n,'rods':len(f['m_Rods']),'boxes':len(f['m_BoxRigids']),'capsules':len(f['m_TaperedCapsuleRigids']),'eligible_point_guard_pairs_before_spatial_culling':sum(bool(a&c['nCollisionMask']) for a in m for c in rigids)})
    report={'baseline':88,'native_stability_88_user_confirmed':True,'method':'27 skeletal poses, rear rays against localized lower-shirt and rear-belt faces; no native cloth simulation','performance':performance,'performance_note':'Mask-eligible pair count is a structural upper bound, not executed contact count, timing or FPS. Baked vertex edits alone add no simulation steps.','trials':trials,'native_cloth_executed':False}
    (out/'analysis.json').write_text(json.dumps(report,indent=2))
    return report

if __name__=='__main__':analyze()
