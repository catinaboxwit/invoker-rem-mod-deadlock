"""Restore all five fingers on private render bones, constrained to the Persona idle."""
import json,re
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,R,transform,hierarchy,worlds,euler
plan=json.loads((ROOT/'config/runtime_v23_plan.json').read_text());ref=json.loads((ROOT/'config/v23_persona_reference.json').read_text());CONTENT=Path(plan['content']);doc=dm.load(str(CONTENT/plan['hero_source_before']));model=next(e for e in doc.elements if e.type=='DmeModel');joints,parents=hierarchy(model);oldworld=worlds(joints,parents);world={**oldworld,**{n:np.array(m) for n,m in ref['bind_world_native'].items()}};mapping=ref['mapping'];locals={};doc.allow_random_ids=True
display=np.array(ref['display_bind_world_native']['hand_R']);axis_error=(R.from_matrix(display[:3,:3]).inv()*R.from_matrix(oldworld['hand_R'][:3,:3])).magnitude();assert axis_error<1e-4,axis_error
newjoints={}
for source,n in mapping.items():
 parent=ref['parents'][source];m=np.linalg.inv(world[parent])@world[n];locals[n]=m;tr=doc.add_element(n,'DmeTransform');tr['position']=dm.Vector3(m[:3,3].tolist());tr['orientation']=dm.Quaternion(R.from_matrix(m[:3,:3]).as_quat().tolist());joint=doc.add_element(n,'DmeJoint');joint['transform']=tr;joint['children']=dm.make_array([],dm.Element);newjoints[n]=joint;model['jointList'].append(joint)
 for base in model['baseStates']:
  bt=doc.add_element(n,'DmeTransform');bt['position']=tr['position'];bt['orientation']=tr['orientation'];base['transforms'].append(bt)
for source,n in mapping.items():
 parent=ref['parents'][source];(newjoints[parent] if parent in newjoints else joints[parent])['children'].append(newjoints[n])
body=next(e for e in doc.elements if e.type=='DmeMesh' and e.name=='Invoker_Body');v=body['currentState'];names=[j.name for j in model['jointList']];affected=[]
for row in ref['refitted_hand_geometry']:
 i=row['vertex'];assert np.linalg.norm(np.array(list(v['position$0'][i]))-row['old_position_source'])<.005,(i,'source vertex correspondence')
 v['position$0'][i]=dm.Vector3(row['position_source'])
normal_by_vertex={row['vertex']:row['normal'] for row in ref['refitted_hand_geometry']}
# Normals are face-corner indexed; positions/skin are source-vertex indexed.
for corner,vertex in enumerate(v['position$0Indices']):
 if vertex in normal_by_vertex:v['normal$0'][v['normal$0Indices'][corner]]=dm.Vector3(normal_by_vertex[vertex])
for row in ref['restored_weights']:
 i=row['vertex'];weights=sorted(row['weights'].items(),key=lambda r:-r[1]);assert len(weights)<=4;total=sum(w for n,w in weights)
 for k in range(4):v['blendindices$0'][i*4+k]=names.index(weights[k][0]) if k<len(weights) else 0;v['blendweights$0'][i*4+k]=weights[k][1]/total if k<len(weights) else 0.
 affected.append(i)
target=CONTENT/plan['hero_dmx'];target.parent.mkdir(parents=True,exist_ok=True);doc.write(str(target),'binary',9)
baseplan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());text=(Path(baseplan['content'])/plan['hero_model']).read_text();md=parse_kv3(text);nodes=md['rootNode']['children'];next(n for n in nodes if n['_class']=='RenderMeshList')['children'][0]['filename']=plan['hero_dmx'];skeleton=next(n for n in nodes if n['_class']=='Skeleton');bone_nodes={n.get('name'):n for n in walk(skeleton) if n.get('_class')=='Bone'}
for source,n in mapping.items():
 m=locals[n];bone_nodes[n]={'_class':'Bone','name':n,'origin':m[:3,3].tolist(),'angles':euler(R.from_matrix(m[:3,:3]).as_quat()),'do_not_discard':True,'children':[]}
for source,n in mapping.items():bone_nodes[ref['parents'][source]].setdefault('children',[]).append(bone_nodes[n])
constraints=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];new=[]
for n,q in ref['finger_rotations_relative_hand'].items():
 item={'_class':'AnimConstraintParent','name':'persona_claw23_'+n,'children':[{'_class':'AnimConstraintSlave','parent_bone':n,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'hand_R','weight':1.,'relative_origin':ref['finger_positions_relative_hand_source'][n],'relative_angles':euler(q)}]};constraints.append(item);new.append(item)
out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',text.splitlines()[0]+'\n'+serialize(md)+'\n');out=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',out);(CONTENT/plan['hero_model']).write_text(out)
report={'new_finger_bones':list(mapping.values()),'changed_body_vertices':affected,'independent_pinky':True,'hand_refitted_uniformly_to_preserve_persona_finger_proportions':True,'other_mesh_positions_morphs_and_weights_preserved':True,'finger_constraints':new,'native_display_hand_axis_error_radians':axis_error}
(ROOT/'config/v23_claw.json').write_text(json.dumps(report,indent=2));print('AUTHORED',len(new),'finger constraints;',len(affected),'hand vertices')
