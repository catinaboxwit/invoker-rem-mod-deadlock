"""Separate source asymmetry, skeletal pose and cloth coefficient differences."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from garment_frames47 import bind_world
parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components']
left=np.array(parts[1]['ids']);right=np.array(parts[2]['ids']);plans={v:json.loads((ROOT/f'config/runtime_v{v}_plan.json').read_text()) for v in (60,63,69,72,73,74)}
meshes={v:next(e for e in dm.load(str(Path(p['content'])/p['hero_dmx'])).elements if e.type=='DmeMesh' and e.name=='PersonaCape60_Main') for v,p in plans.items()};pos={v:np.array(m['currentState']['position$0']) for v,m in meshes.items()}
mirrored=pos[60][left]*[1,-1,1];row,col=linear_sum_assignment(np.linalg.norm(mirrored[:,None]-pos[60][right][None],axis=2));left=left[row];right=right[col]
source=[];posed=[]
for v,p in plans.items():
 xyz=pos[v];diff=(xyz[right]-xyz[left]*[1,-1,1])*2.54;source.append({'build':v,'right_minus_left_depth_cm_mean':float(diff[:,0].mean()),'depth_cm_p05_p95':np.quantile(diff[:,0],[.05,.95]).tolist(),'vertical_cm_mean':float(diff[:,2].mean()),'mirror_rms_cm':float(np.sqrt(np.mean(np.sum(diff**2,axis=1))))})
 if v not in (60,69,73,74):continue
 g=Gltf(ROOT/f'assets/compiled_review/v{v}_garments.gltf');cape=next(x for x in g.primitives if x['material']=='persona_cape60');s=json.loads((ROOT/f'reports/v{v}_model.json').read_text())['m_modelSkeleton'];bind=bind_world(s);frame=bind[s['m_boneName'].index('root_motion')]@np.linalg.inv(g.rest[g.names['root_motion']]);native=(frame@np.c_[cape['positions'],np.ones(len(cape['positions']))].T).T[:,:3];dl,il=cKDTree(native).query(xyz[left]*.0254);dr,ir=cKDTree(native).query(xyz[right]*.0254);assert max(dl.max(),dr.max())<3e-6
 for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s'):
  end=max(float(g.acc(x['input'])[-1,0]) for x in g.anim[clip]['samplers'])
  for t in (0,end*.5):
   world=g.worlds(clip,t);spine=g.names['spine_3'];spine_rest=bind[s['m_boneName'].index('spine_3')];alignment=spine_rest@np.linalg.inv(frame@world[spine]@np.linalg.inv(frame@g.rest[spine])@spine_rest)@frame
   pp=g.pose(cape,world);torso=(alignment@np.c_[pp,np.ones(len(pp))].T).T[:,:3];difference=(torso[ir]-torso[il]*[1,-1,1])*100
   posed.append({'build':v,'clip':clip,'time':t,'right_minus_left_depth_cm_mean':float(difference[:,0].mean()),'depth_cm_p05_p95':np.quantile(difference[:,0],[.05,.95]).tolist(),'vertical_cm_mean':float(difference[:,2].mean())})
p=plans[74];doc=dm.load(str(Path(p['content'])/'models/invoker_rem/personacape60/proxy_4.dmx'));mesh=next(e for e in doc.elements if e.type=='DmeMesh');state=mesh['currentState'];pts=np.array(state['position$0']);rows,cols=linear_sum_assignment(np.linalg.norm(pts[0:10,None]*[1,-1,1]-pts[None,26:36],axis=2));pairs=list(zip(rows.tolist(),(cols+26).tolist()));physics=json.loads((ROOT/'reports/v74_physics.json').read_text())['m_pFeModel'];lookup={n:i for i,n in enumerate(physics['m_CtrlName'])};proxy=[]
for a,b in pairs:
 record={'left_slot':a,'right_slot':b,'source_depth_difference_cm':float((pts[b,0]-pts[a,0])*2.54),'fields':{}}
 for key in ('cloth_enable$0','cloth_mass$0','cloth_goal_strength_v2$0','cloth_goal_damping$0','cloth_drag$0','cloth_gravity$0','cloth_collision_radius$0'):
  values=state[key];record['fields'][key]=[float(values[a]),float(values[b])]
 ia,ib=lookup[f'$cloth_m1p{a}'],lookup[f'$cloth_m1p{b}'];record['compiled_inverse_mass']=[physics['m_NodeInvMasses'][ia],physics['m_NodeInvMasses'][ib]];record['compiled_integrators_equal']=physics['m_NodeIntegrator'][ia]==physics['m_NodeIntegrator'][ib];proxy.append(record)
# Trace the actual stationary long-proxy attachments into idle torso space.
proxy_names=[j.name for j in next(e for e in doc.elements if e.type=='DmeModel')['jointList']];proxy_ids=np.array(state['blendindices$0']).reshape(-1,4);proxy_weights=np.array(state['blendweights$0']).reshape(-1,4)
world=g.worlds('weapon_stand_idle',0);palette={g.nodes[j]['name']:world[j]@cape['bind'][k] for k,j in enumerate(cape['joints'])};units=np.eye(4);units[:3,:3]*=.0254;to_gltf=np.linalg.inv(frame)@units;spine=g.names['spine_3'];spine_rest=bind[s['m_boneName'].index('spine_3')];alignment=spine_rest@np.linalg.inv(frame@world[spine]@np.linalg.inv(frame@g.rest[spine])@spine_rest)@frame
attachments=[]
for a,b in [(0,26),(3,29)]:
 goals=[];bindings=[]
 for index in (a,b):
  bindings.append({proxy_names[j]:float(w) for j,w in zip(proxy_ids[index],proxy_weights[index]) if w>0});motion=sum(float(w)*palette[proxy_names[j]] for j,w in zip(proxy_ids[index],proxy_weights[index]) if w>1e-9);goals.append((alignment@motion@to_gltf@np.r_[pts[index],1])[:3])
 attachments.append({'slots':[a,b],'skin_bindings':bindings,'right_minus_mirrored_left_idle_cm':((goals[1]-goals[0]*[1,-1,1])*100).tolist()})
rig={n:g.nodes[g.parents[g.names[n]]]['name'] for n in ['iv_cloth_dota_cape_tail_a_0_l','iv_cloth_dota_cape_tail_a_0_r']}
report={'reference':'Build60 freshly transferred cape; right=character right/hand_R (negative nativeY)','depth_sign':'Positive right-minus-left means right is farther forward/closer to torso at matched vertices; torso-aligned skeletal evaluation, not simulated cloth.','source_geometry':source,'torso_aligned_pose':posed,'proxy_pairs':proxy,'fixed_idle_attachments':attachments,'long_root_parents':rig,'short_support':'spine_3 (all rendered short vertices)','native_physics_simulated':False,'mod_changed':False}
(ROOT/'reports/cape_asymmetry74.json').write_text(json.dumps(report,indent=2));print('SOURCE',json.dumps(source));print('IDLE',json.dumps([x for x in posed if x['clip']=='weapon_stand_idle']));print('PROXY',json.dumps([{k:v for k,v in x.items() if k!='fields'} for x in proxy]));print('PAINT DIFFERENCES',json.dumps([{**{'slots':[x['left_slot'],x['right_slot']]},**{k:v for k,v in x['fields'].items() if v[0]!=v[1]}} for x in proxy]))
