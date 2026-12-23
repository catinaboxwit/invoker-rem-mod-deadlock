"""Show changed short-layer guard space; this does not run native cloth."""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from measure_rear_clearance76 import prepare
from patch_kv5_numbers53 import decode_numbers
from kv3_resource_writer import blocks

g,body,cape,faces,regions,frame=prepare(87)
def native(part):return (frame@np.c_[part['positions'],np.ones(len(part['positions']))].T).T[:,:3]
bp,cp=native(body),native(cape);z=.6073141524
def sections(triangles):
    result=[]
    for t in triangles:
        points=[]
        for a,b in zip(t,np.roll(t,1,axis=0)):
            if (a[2]-z)*(b[2]-z)<0:points.append(a+(b-a)*(z-a[2])/(b[2]-a[2]))
        if len(points)==2:result.append(np.array(points))
    return result
def matrix(p):
    m=np.eye(4);m[:3,3]=np.array(p[:3])*.0254;m[:3,:3]=Rotation.from_quat(p[4:]).as_matrix();return m
fe=decode_numbers(dict(blocks((ROOT/'staging/v88_compiled/models/heroes_wip/familiar/familiar_wip.vmdl_c').read_bytes())[1])[b'PHYS'])['m_pFeModel']
fig,axes=plt.subplots(1,2,figsize=(12,6),sharex=True,sharey=True)
for ax,current in zip(axes,(False,True)):
    boxes=fe['m_BoxRigids'][13:] if current else fe['m_BoxRigids'][1:13];color='#b1d4ba' if current else '#d7dce2'
    for b in boxes:
        w=matrix(fe['m_InitPose'][b['nNode']])@matrix(b['tmFrame2']);half=np.array(b['vSize'])*.0254;c=w[:3,3]
        if abs(z-c[2])>half[2]:continue
        ax.add_patch(Rectangle(((c[1]-half[1])*100,(-c[0]-half[0])*100),2*half[1]*100,2*half[0]*100,facecolor=color,alpha=.7,zorder=0))
        ax.plot([(c[1]-half[1])*100,(c[1]+half[1])*100],[(-c[0]+half[0])*100]*2,color='#3d8c56' if current else '#687783',lw=2)
    ax.plot([],[],color='#3d8c56' if current else '#687783',lw=2,label='Body-guard rear surface seen by short layer')
    for tri in sections(bp[faces]):ax.plot(tri[:,1]*100,-tri[:,0]*100,color='#517e91',lw=1)
    ax.plot([],[],color='#517e91',label='Shirt mesh section')
    for label,color in [('short','#8156ae'),('long','#b07c0c')]:
        for tri in sections(cp[cape['faces'][regions[label]]]):ax.plot(tri[:,1]*100,-tri[:,0]*100,color=color,lw=2)
        ax.plot([],[],color=color,lw=2,label=label.capitalize()+' mesh section')
    for c in fe['m_TaperedCapsuleRigids']:
        if not c['nCollisionMask']&16 or c['nCollisionMask'] not in (16,1040):continue
        a,b=(matrix(fe['m_InitPose'][c['nNode']])@np.c_[np.array(c['vSphere'])[:,:3]*.0254,np.ones(2)].T).T[:,:3]
        if (a[2]-z)*(b[2]-z)>0 or abs(a[2]-b[2])<1e-8:continue
        q=a+(b-a)*(z-a[2])/(b[2]-a[2]);ax.scatter(q[1]*100,-q[0]*100,s=32,c='#c54242',marker='x',zorder=7)
    ax.scatter([],[],s=32,c='#c54242',marker='x',label='Layer separator center')
    ax.set(xlim=(-30,30),ylim=(8,34),xlabel='Lateral position (cm)',title='Build 88: fitted guards for short only' if current else 'Build 87: oversized guards select short')
    ax.grid(alpha=.15)
axes[0].set_ylabel('Distance behind model origin (cm)')
axes[1].legend(loc='upper center',bbox_to_anchor=(-.08,-.16),ncol=2,fontsize=8)
fig.suptitle('Rest-pose guard section at rib height 60.7 cm; visible meshes unchanged',fontsize=12)
fig.text(.5,.06,'Existing long-layer body guards remain in Build 88 but are excluded from short contact.\nStatic geometry view only; native cloth motion was not simulated.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.2,1,.95));out=ROOT/'reports/build88';fig.savefig(out/'guard_corridor_comparison.png',dpi=160);plt.close(fig)
print('Wrote Build88 static guard comparison')
