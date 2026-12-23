"""Plot authored control rails and measure rendered shirt versus capsule proxies."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from runtime_common import ROOT
from cloth_pose46 import Gltf
from garment_frames47 import bind_world,native_pose_bank

OUT=ROOT/'reports/cape_investigation'
report=json.loads((OUT/'rig_and_environment.json').read_text())
fig,axes=plt.subplots(1,3,figsize=(12,5.5),sharex=True,sharey=True)
for ax,b in zip(axes,(43,58,59)):
    controls=report['rigs'][str(b)]['native_bind_cape_controls_m']
    for chain in range(5):
        pts=np.array([controls[f'iv_cloth_cape_{chain}_{k}'] for k in range(4)])*100
        ax.plot(-pts[:,0],pts[:,2],'-o',color=('#9aabb7' if chain in (1,2,3) else '#6d36bc' if chain==0 else '#df8b30'),alpha=.45 if chain in (1,2,3) else 1,lw=1.5 if chain in (1,2,3) else 2.5,label=f'Chain {chain}')
    ax.set_title({43:'Build 43 / 44 / 45\nOriginal alternating-depth rails',58:'Build 58\nRails straightened; mesh edit used wrong axis',59:'Build 59\nOuter rails changed; inner three restored'}[b],fontsize=10)
    ax.set_xlabel('Native backward coordinate (cm)')
    ax.grid(alpha=.18);ax.set_xlim(0,55);ax.set_ylim(28,83)
axes[0].set_ylabel('Height (cm)')
axes[0].legend(fontsize=8,loc='lower left')
fig.suptitle('Cape controls already turn inward in the older build',fontsize=14,y=.98)
fig.text(.5,.02,'Authored bind controls, shown from the side. These are control rails, not fabric outlines or native cloth simulation.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.05,1,.94));fig.savefig(OUT/'cape_control_rails.png',dpi=160);plt.close(fig)

measurements={}
for build,path in [(44,'v44_review_book.gltf'),(59,'v59_garments.gltf')]:
    g=Gltf(ROOT/'assets/compiled_review'/path)
    data=json.loads((OUT/f'build{build}_DATA.json').read_text());s=data['m_modelSkeleton']
    fe=json.loads((OUT/f'build{build}_PHYS.json').read_text())['m_pFeModel']
    body=next(p for p in g.primitives if p['material']=='invoker_kid_body')
    chosen=body['used'][(body['positions'][body['used'],1]>.60)&(body['positions'][body['used'],1]<.90)&(body['positions'][body['used'],2]<0)&(np.abs(body['positions'][body['used'],0])<.10)]
    nr=s['m_boneName'].index('root_motion');a=bind_world(s)[nr]@np.linalg.inv(g.rest[g.names['root_motion']])
    capsule=next(r for r in fe['m_TaperedCapsuleRigids'] if fe['m_CtrlName'][r['nNode']]=='spine_0' and r['nCollisionMask']==(15 if build==44 else 8))
    aa,bb=np.array(capsule['vSphere'])*.0254;axis=bb[:3]-aa[:3];ni=s['m_boneName'].index('spine_0');rows=[]
    for clip in ['weapon_stand_idle','weapon_run_s','ability_stand_cast']:
        if clip not in g.anim:continue
        world=g.worlds(clip,0);pose=native_pose_bank(g,s,world)
        posed=g.pose(body,world)[chosen]
        local=(np.linalg.inv(pose[ni])@a@np.c_[posed,np.ones(len(posed))].T).T[:,:3]
        t=(local-aa[:3])@axis/(axis@axis);eligible=(t>=0)&(t<=1)
        radial=np.linalg.norm(local[eligible]-(aa[:3]+t[eligible,None]*axis),axis=1)
        radius=aa[3]+t[eligible]*(bb[3]-aa[3]);margin=radial-radius
        rows.append({'clip':clip,'time':0,'eligible_rear_shirt_vertices':int(eligible.sum()),'capsule_radius_m':float(aa[3]),
          'radial_distance_median_p90_p99_m':np.quantile(radial,[.5,.9,.99]).tolist(),
          'vertices_beyond_capsule_by_over_8mm':int((margin>.008).sum())})
    measurements[build]=rows
(OUT/'proxy_measurements.json').write_text(json.dumps({'native_cloth_simulated':False,'selection':'Body material, rest height 0.60-0.90m, rear half, lateral coordinate within 0.10m of center; vertices projected onto the finite spine_0 capsule axis. Surface sample diagnostic, not an optimized collider fit.','measurements':measurements},indent=2))
print(json.dumps(measurements,indent=2))
