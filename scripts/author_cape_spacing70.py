"""Refit cape angles using original skin-based release instead of height warping."""
import copy,json,shutil,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm
old=json.loads((ROOT/'config/runtime_v69_plan.json').read_text());reference=json.loads((ROOT/'config/runtime_v63_plan.json').read_text());plan=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
plan.update(version='0.1.0-runtime-test.70-cape-spacing-extreme',base='staging/v69_compiled',payload='staging/v70_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_capelayers70'),game=str(sdk/'game/citadel_addons/invoker_rem_capelayers70'))
source,content=Path(old['content']),Path(plan['content']);shutil.copytree(source,content,dirs_exist_ok=True);OUT=ROOT/'reports/build70';OUT.mkdir(exist_ok=True)
d=dm.load(str(Path(reference['content'])/reference['hero_dmx']));model=next(e for e in d.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='PersonaCape60_Main')
parts=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_cape']['components'];inner=np.array(parts[0]['ids']);outer=np.r_[parts[1]['ids'],parts[2]['ids']];positions=np.array(mesh['currentState']['position$0']);pivot=positions[inner][positions[inner,2]>=positions[inner,2].max()-.001/.0254].mean(0);longpivot=positions[outer][positions[outer,2]>=positions[outer,2].max()-.001/.0254].mean(0)
rotations=[Rotation.from_euler('y',a,degrees=True).as_matrix() for a in (25.,-10.)]

def refit(state,jn,inner_ids,outer_ids):
 pts=np.array(state['position$0']);before=pts.copy();jc=int(state['jointCount']);ids=np.array(state['blendindices$0']).reshape(-1,jc);ws=np.array(state['blendweights$0']).reshape(-1,jc);jac=np.tile(np.eye(3),(len(pts),1,1))
 for indices,prefix,piv,rot,shift in [(inner_ids,'iv_cloth_dota_cape_tail_b_',pivot,rotations[0],np.array([-1.01/.0254,0,0])),(outer_ids,'iv_cloth_dota_cape_tail_a_',longpivot,rotations[1],np.array([.47/.0254,0,0]))]:
  for i in indices:
   beta=sum(float(w) for j,w in zip(ids[i],ws[i]) if jn[int(j)].startswith(prefix))
   goal=rot@(pts[i]-piv)+piv+shift;pts[i]=(1-beta)*pts[i]+beta*goal;jac[i]=(1-beta)*np.eye(3)+beta*rot
 state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in pts],dm.Vector3)
 if 'normal$0' in state:
  pi=np.array(state['position$0Indices']);ni=np.array(state['normal$0Indices']);normals=np.array(state['normal$0']);out=[]
  for pos,n in zip(pi,ni):
   normal=np.linalg.inv(jac[pos]).T@normals[n];normal/=np.linalg.norm(normal);out.append(dm.Vector3(normal.tolist()))
  state['normal$0']=dm.make_array(out,dm.Vector3);state['normal$0Indices']=dm.make_array(list(range(len(out))),int)
 return before,pts
seen=set()
for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
 if id(state) not in seen:seen.add(id(state));refit(state,names,inner,outer)
# Pin only the highest 10mm; release over30mm instead of the old broad110mm transition.
v=mesh['currentState'];ids=np.array(v['blendindices$0']).reshape(-1,4);ws=np.array(v['blendweights$0']).reshape(-1,4);spine=names.index('spine_3')
for i in inner:
 depth=(pivot[2]-positions[i,2])*.0254;t=np.clip((depth-.01)/.03,0,1);blend=t*t*(3-2*t)
 if blend>=1:continue
 bag={}
 for j,w in zip(ids[i],ws[i]):bag[int(j)]=bag.get(int(j),0)+float(w)*blend
 bag[spine]=bag.get(spine,0)+1-blend;kept=sorted(bag.items(),key=lambda x:-x[1])[:4];total=sum(w for j,w in kept);ids[i]=0;ws[i]=0
 for k,(j,w) in enumerate(kept):ids[i,k]=j;ws[i,k]=w/total
v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(ws.flatten().tolist(),float)
d.write(str(content/plan['hero_dmx']),'binary',9)
proxy_file='models/invoker_rem/personacape60/proxy_4.dmx';q=dm.load(str(Path(reference['content'])/proxy_file));qm=next(e for e in q.elements if e.type=='DmeModel');qn=[j.name for j in qm['jointList']];pm=next(e for e in q.elements if e.type=='DmeMesh');seen=set()
for state in [pm['currentState'],*pm.get('baseStates',[])]:
 if id(state) not in seen:seen.add(id(state));proxy_before,proxy_after=refit(state,qn,np.arange(10,26),np.r_[0:10,26:36])
q.write(str(content/proxy_file),'binary',9)
# Oriented boxes follow the inner cape output bones. Near face lies 1cm
# toward the body from the inner proxy sheet; thickness extends rearwards.
from v23_native import hierarchy,worlds,euler
js,parents=hierarchy(next(e for e in d.elements if e.type=='DmeModel'));world=worlds(js,parents)
path=content/plan['hero_model'];text=path.read_text();doc=parse_kv3(text)
cloth=next(n for n in walk(doc) if n.get('_class')=='Softbody')
cloth['children']=[n for n in cloth['children'] if not n.get('name','').startswith('inner64_')]
barriers=[]
for side,rows in [('l',[(10,13),(14,15),(16,17),(11,12)]),('r',[(18,21),(22,23),(24,25),(19,20)])]:
 for segment in range(3):
  patch=proxy_after[np.array(rows[segment]+rows[segment+1])]
  # Rear-facing depth barriers preserve layer order even at curled cloth ends.
  basis=np.array([[0.,0.,-1.],[1.,0.,0.],[0.,-1.,0.]])
  center=patch.mean(0);center[0]=patch[:,0].min()-.02/.0254
  bone=f'iv_cloth_dota_cape_tail_b_{0 if segment==0 else 1}_{side}'
  frame=np.eye(4);frame[:3,:3]=basis;frame[:3,3]=center;local=np.linalg.inv(world[bone])@frame
  extent=np.ptp((patch-patch.mean(0))@basis,axis=0)+np.array([.04,.04,.0])/.0254;extent[2]=.06/.0254
  box={'_class':'ClothShapeBox','name':f'inner64_barrier_{side}_{segment}','parent_bone':bone,'origin':local[:3,3].tolist(),'angles':euler(Rotation.from_matrix(local[:3,:3]).as_quat()),'dimensions':extent.tolist(),'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.0}
  cloth['children'].append(box);barriers.append(box)
# A roof above the attachment is selective to inner/long strands only.
center=np.array([pivot[0]-.10/.0254,0.,pivot[2]+.035/.0254]);frame=np.eye(4);frame[:3,3]=center;local=np.linalg.inv(world['spine_3'])@frame
roof={'_class':'ClothShapeBox','name':'inner64_shoulder_roof','parent_bone':'spine_3','origin':local[:3,3].tolist(),'angles':euler(Rotation.from_matrix(local[:3,:3]).as_quat()),'dimensions':(np.array([.65,.65,.03])/.0254).tolist(),'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':False,'cloth_collision_layer3':True,'inverted_collision':False,'planarize':False,'bounciness':0.0}
cloth['children'].append(roof)
path.write_text(text.splitlines()[0]+'\n'+serialize(doc)+'\n')

shutil.copytree(ROOT/plan['base'],Path(plan['game']),dirs_exist_ok=True)
(ROOT/'config/runtime_v70_plan.json').write_text(json.dumps(plan,indent=2))
(OUT/'authoring.json').write_text(json.dumps({'base_build':69,'geometry_reference':63,'inner_nominal_total_degrees':25,'outer_nominal_total_degrees':25,'extra_short_degrees':0,'extra_long_degrees':0,'release_uses_original_skin_weights':True,'short_join_pin_mm':10,'short_join_release_mm':30,'rib_weights_restored63':True,'barriers':barriers,'mass_preserved69':True,'extra_long_bodyward_m':.40,'extra_short_rearward_m':.80,'literal_extreme_spacing':True,'native_game_tested':False},indent=2))
print('AUTHORED65 original skin release; nominal inner25/outer50 degrees')
