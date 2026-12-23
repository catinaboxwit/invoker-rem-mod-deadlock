"""Visualize actual original garment pieces and recoverable proxy sheets."""
import json,collections
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection,Line3DCollection
from cloth_pose46 import Gltf
from runtime_common import ROOT

OUT=ROOT/'reports/cape_transfer';r=json.loads((OUT/'cape_structure_analysis.json').read_text())
fe=json.loads((OUT/'dota_persona_PHYS.json').read_text())['m_pFeModel'];native=np.array(fe['m_InitPose'])[:,:3]*.0254
def visible_coordinates(p):return np.array(p)[:,[0,2,1]]*np.array([1,-1,1])
def native_coordinates(p):return np.array(p)[:,[1,0,2]]*np.array([1,-1,1])
points=native_coordinates(native)
elems=fe['m_SourceElems'];at=4;faces=[]
for arity,count in enumerate(elems[:4],1):
 for _ in range(count):
  face=elems[at:at+arity];at+=arity
  if arity>=3:faces.append(face)

def panel(ax,title):
 ax.set_title(title,fontsize=11,pad=10);ax.set_xlabel('Lateral (m)',fontsize=8);ax.set_ylabel('Backward (m)',fontsize=8);ax.set_zlabel('Height (m)',fontsize=8)
 ax.tick_params(labelsize=7);ax.view_init(elev=17,azim=65);ax.set_box_aspect((1,1,1.15));ax.grid(alpha=.1)

def draw_visible(ax,label,colors,alpha=1.):
 g=Gltf(OUT/(label+'.gltf'));p=g.primitives[0];xyz=visible_coordinates(p['positions'])
 for comp in r['visible_parts'][label]['components']:
  ids=set(comp['ids']);fs=[f for f in p['faces'] if set(map(int,f))<=ids]
  color=colors.get(comp['component'],'#aeb8c2');mesh=Poly3DCollection(xyz[fs],facecolor=color,edgecolor='none',alpha=alpha)
  ax.add_collection3d(mesh)
 ax.auto_scale_xyz(xyz[:,0],xyz[:,1],xyz[:,2])

def draw_proxy(ax,group,color):
 ids=r['physics']['dota_persona']['proxy_groups'][group]['node_ids'];selected=set(ids)
 fs=[f for f in faces if set(f)<=selected]
 ax.add_collection3d(Poly3DCollection([points[f] for f in fs],facecolor=color,edgecolor=color,alpha=.24,lw=1.2))
 edges=[points[rod['nNode']] for rod in fe['m_Rods'] if set(rod['nNode'])<=selected]
 ax.add_collection3d(Line3DCollection(edges,colors=color,lw=.65,alpha=.5))
 for fixed,marker,cc in [(True,'s','#d33240'),(False,'o',color)]:
  ii=[i for i in ids if (i<fe['m_nStaticNodes'])==fixed]
  ax.scatter(*points[ii].T,c=cc,marker=marker,s=22 if fixed else 9,depthshade=False)
 return points[ids]

fig=plt.figure(figsize=(13,10));axes=[fig.add_subplot(2,2,i+1,projection='3d') for i in range(4)]
draw_visible(axes[0],'dota_cape',{0:'#1b9e9a',1:'#aa65ca',2:'#e5a443'})
panel(axes[0],'Visible cape: center drape + two outer tails\n804 vertices / 1,024 triangles')
axes[0].legend(handles=[Line2D([0],[0],color=c,lw=5,label=n) for c,n in [('#1b9e9a','Center drape (b bones)'),('#aa65ca','Outer tail (a bones)'),('#e5a443','Other outer tail (a bones)')]],loc='upper left',fontsize=8)
pp=draw_proxy(axes[1],'proxy4','#6750a4');axes[1].auto_scale_xyz(pp[:,0],pp[:,1],pp[:,2]);panel(axes[1],'Original cape proxy: four strips, 36 points\n8 pinned + 28 simulated / drives 10 cape bones')
draw_visible(axes[2],'dota_shoulder',{0:'#648bcc',1:'#648bcc',4:'#de8a27',8:'#de8a27',9:'#de8a27',3:'#4a9e69',12:'#4a9e69',13:'#4a9e69'})
panel(axes[2],'Shoulder item includes collar, bow/ribbons,\nfront tie and rigid decorations')
axes[2].legend(handles=[Line2D([0],[0],color=c,lw=5,label=n) for c,n in [('#648bcc','Collar / shoulder halves'),('#de8a27','Rear bow / ribbons'),('#4a9e69','Tie-related pieces'),('#aeb8c2','Rigid / torso decorations')]],loc='upper left',fontsize=8)
pp=np.r_[draw_proxy(axes[3],'proxy5','#477cc6'),draw_proxy(axes[3],'proxy0','#de8a27'),draw_proxy(axes[3],'proxy8','#4a9e69')];axes[3].auto_scale_xyz(pp[:,0],pp[:,1],pp[:,2]);panel(axes[3],'Separate proxy structures: collar 26 points,\nbow 12, tie 15; distinct gravity and damping')
axes[3].legend(handles=[Line2D([0],[0],marker='s',color='none',markerfacecolor='#d33240',label='Pinned cloth points')],loc='upper left',fontsize=8)
fig.suptitle('Invoker Persona: visible garments and the hidden structures that move them',fontsize=15,y=.98)
fig.text(.5,.02,'Original compiled Dota models; rest geometry and recovered source elements. Shaded proxy faces show topology, not mesh self-collision or a running simulation.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.05,1,.95));fig.savefig(OUT/'original_cape_parts_and_proxies.png',dpi=160);plt.close(fig)

for group in ('proxy4','proxy5','proxy0','proxy8'):
 ids=r['physics']['dota_persona']['proxy_groups'][group]['node_ids'];mapping={n:i+1 for i,n in enumerate(ids)}
 lines=['# Recovered Dota cloth proxy; meters, X lateral, Y backward, Z up. Geometry only.']
 lines.extend('v '+' '.join(f'{v:.9g}' for v in points[i]) for i in ids)
 lines.extend('f '+' '.join(str(mapping[i]) for i in f) for f in faces if set(f)<=set(ids))
 (OUT/(group+'.obj')).write_text('\n'.join(lines)+'\n')

original=json.loads((OUT/'dota_persona_DATA.json').read_text())['m_modelSkeleton'];target=json.loads((OUT/'port59_DATA.json').read_text())['m_modelSkeleton'];existing=set(target['m_boneName']);names=original['m_boneName'];mapping={}
for i,n in enumerate(names):
 if not n.startswith(('cape_tail_','cape_collar_','bow_rear_','tie_')):continue
 parent=names[original['m_nParent'][i]] if original['m_nParent'][i]>=0 else None
 dest='iv_cloth_dota_'+n;mapping[n]={'target_name':dest,'target_exists':dest in existing,'original_parent':parent,
  'target_parent':'iv_cloth_dota_'+parent if parent and parent.startswith(('cape_tail_','cape_collar_','bow_rear_','tie_')) else parent}
selected={i for group in ('proxy4','proxy5','proxy0','proxy8') for i in r['physics']['dota_persona']['proxy_groups'][group]['node_ids']}
outputs={i for i,n in enumerate(fe['m_CtrlName']) if n in mapping};keep=selected|outputs
blueprint={'source_model':'models/heroes/invoker_kid/invoker_kid.vmdl_c','intended_target_base':59,'authored_or_compiled':False,
 'purpose':'Reference data for a future isolated reconstruction; this is not an installable mod or complete compiler input.',
 'proxy_nodes':len(selected),'pinned_proxy_nodes':sum(i<fe['m_nStaticNodes'] for i in selected),'simulated_proxy_nodes':sum(i>=fe['m_nStaticNodes'] for i in selected),
 'render_output_bones':len(outputs),'bone_mapping':mapping,
 'nodes':[{'source_id':i,'name':fe['m_CtrlName'][i],'initial_pose_source_units':fe['m_InitPose'][i],
  'inverse_mass':fe['m_NodeInvMasses'][i],'integrator':fe['m_NodeIntegrator'][i]} for i in sorted(keep)],
 'source_elements':[f for f in faces if set(f)<=selected],
 'rods':[row for row in fe['m_Rods'] if set(row['nNode'])<=selected],
 'ctrl_offsets':[row for row in fe['m_CtrlOffsets'] if row['nCtrlChild'] in selected],
 'soft_offsets':[row for row in fe['m_CtrlSoftOffsets'] if row['nCtrlChild'] in selected],
 'node_bases':[row for row in fe['m_NodeBases'] if row['nNode'] in outputs],
 'reverse_offsets':[row for row in fe['m_ReverseOffsets'] if row['nBoneCtrl'] in outputs],
 'fit_matrix_records':[row for row in fe['m_FitMatrices'] if row['nNode'] in outputs],
 'fit_weights_full_table':fe['m_FitWeights'],
 'constraints':['Retarget proxy positions and render binds together to the current fitted mesh.','Recompute all node indices, hashes, offsets, local bases, masses, rods and collision masks through compilation.','Do not paste this source PHYS over the Rem model.','Original render-bone skin weights must be restored on matching current cape/collar/bow/tie regions.','Original runtime motion and self-collision are not verified by this reference export.']}
(OUT/'transfer_blueprint.json').write_text(json.dumps(blueprint,indent=2));print('Saved diagram, four proxy OBJs, and transfer blueprint:',len(selected),'proxy nodes,',len(outputs),'render output bones.')
