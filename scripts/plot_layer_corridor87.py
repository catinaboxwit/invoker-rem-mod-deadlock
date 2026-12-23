"""Static model-space section of the guard corridor; not a native simulation."""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from runtime_common import ROOT
from measure_rear_clearance76 import prepare,rear_depth
g,body,cape,torsofaces,regions,frame=prepare(87);out=ROOT/'reports/build87/layer_relationship';report=json.loads((out/'analysis.json').read_text());geo=json.loads((out/'guard_geometry.json').read_text());example=report['rib_level_control_point_example'];z=example['short_native_cm'][2]/100
def native(part):return (frame@np.c_[part['positions'],np.ones(len(part['positions']))].T).T[:,:3]
bp,cp=native(body),native(cape)
def sections(triangles):
 result=[]
 for t in triangles:
  points=[]
  for a,b in zip(t,np.roll(t,1,axis=0)):
   if (a[2]-z)*(b[2]-z)<0:points.append(a+(b-a)*(z-a[2])/(b[2]-a[2]))
  if len(points)==2:result.append(np.array(points))
 return result
fig,ax=plt.subplots(figsize=(10,8));fig.patch.set_facecolor('#fafafa');ax.set_facecolor('#fafafa')
for b in geo['boxes']:
 if b['mask']!=64:continue
 w=np.array(b['world']);size=np.array(b['half_size']);c=w[:3,3]
 if abs(z-c[2])>size[2]:continue
 ax.add_patch(Rectangle(((c[1]-size[1])*100,(-c[0]-size[0])*100),2*size[1]*100,2*size[0]*100,color='#d7dce2',alpha=.55,zorder=0))
 ax.plot([(c[1]-size[1])*100,(c[1]+size[1])*100],[(-c[0]+size[0])*100]*2,color='#687783',lw=2,label='Body-guard rear boundary' if b['index']==4 else None)
for s in sections(bp[torsofaces]):ax.plot(s[:,1]*100,-s[:,0]*100,color='#517e91',lw=1.3,zorder=3)
ax.plot([],[],color='#517e91',label='Actual torso mesh section')
for label,color in [('short','#8156ae'),('long','#b07c0c')]:
 for s in sections(cp[cape['faces'][regions[label]]]):ax.plot(s[:,1]*100,-s[:,0]*100,color=color,lw=2,zorder=4)
 ax.plot([],[],color=color,lw=2,label=f'{label.capitalize()} visible mesh section')
for c in geo['capsules']:
 if c['kind']!='short_long_separator':continue
 a,b=np.array(c['native_endpoints_m'])
 if (a[2]-z)*(b[2]-z)>0 or abs(a[2]-b[2])<1e-8:continue
 p=a+(b-a)*(z-a[2])/(b[2]-a[2]);ax.scatter(p[1]*100,-p[0]*100,s=24,c='#c54242',marker='x',zorder=7)
ax.scatter([],[],s=24,c='#c54242',marker='x',label='Separator center (long only)')
rear=example['shared_body_boxes'][0]['rear_surface_native_x_cm'];target=-rear+1.016
for label,color in [('short','#8156ae'),('long','#b07c0c')]:
 p=np.array(example[label+'_native_cm']);x,y=p[1],-p[0];ax.scatter([x],[y],s=65,color=color,edgecolor='white',zorder=8);ax.annotate('',xy=(x,target),xytext=(x,y),arrowprops={'arrowstyle':'->','color':color,'linestyle':'--','lw':1.6},zorder=8);ax.annotate(label+' control point',(x,y),xytext=(8,-16 if label=='short' else 8),textcoords='offset points',color=color,fontsize=9)
ax.text(-38,36.3,'Dashed arrows: geometric rear-exit direction only.\nActual native contact forces were not measured.',fontsize=9,color='#444')
ax.text(-38,17.2,'Gray area = solid body-guard volume, extending beyond the shirt.\nThe layer separators and short control points lie inside it.',fontsize=9,color='#444')
ax.set(xlim=(-40,40),ylim=(8,39),xlabel='Lateral position (cm)',ylabel='Distance behind model origin (cm)',title=f'Build 87: rest-pose section at height {z*100:.1f} cm')
ax.grid(alpha=.15);ax.legend(loc='upper center',bbox_to_anchor=(.5,-.13),ncol=2,fontsize=8);fig.tight_layout();fig.savefig(out/'guard_corridor.png',dpi=170);fig.savefig(out/'guard_corridor.svg');plt.close(fig)
# Record whether the torso surface actually fills the guarded location.
samples=np.array([example['short_native_cm'],example['long_native_cm']])/100;rear_depths=rear_depth(bp[torsofaces],samples)
example['actual_torso_rear_x_cm_at_control_yz']=[float(x*100) if np.isfinite(x) else None for x in rear_depths];(out/'analysis.json').write_text(json.dumps(report,indent=2));print('STATIC CORRIDOR87 plot written; torso depths cm',example['actual_torso_rear_x_cm_at_control_yz'])
