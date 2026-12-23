"""Use the original Persona page skin with ten render bones; no book flexes."""
import json,shutil,struct,re
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Slerp
from runtime_common import ROOT,parse_kv3,serialize
from v23_native import dm,R,transform
def token(name):
 b=name.lower().encode();h=0x31415926^len(b);m=0x5bd1e995;i=0
 while i+4<=len(b):
  k=struct.unpack_from('<I',b,i)[0];k=k*m&0xffffffff;k^=k>>24;k=k*m&0xffffffff;h=(h*m&0xffffffff)^k;i+=4
 if i<len(b):h=((h^int.from_bytes(b[i:],'little'))*m)&0xffffffff
 h^=h>>13;h=h*m&0xffffffff;return h^(h>>15)
previous=json.loads((ROOT/'config/runtime_v26_plan.json').read_text());plan=json.loads(json.dumps(previous));plan['version']='0.1.0-runtime-test.27-skeletal-book';plan['base']='staging/v26_compiled';plan['content']=plan['content'].replace('invoker_rem_book26','invoker_rem_book27');plan['game']=plan['game'].replace('invoker_rem_book26','invoker_rem_book27');plan['native_case_dmx']='models/invoker_rem/book27/skeletal_book.dmx';shutil.copytree(previous['content'],plan['content'],dirs_exist_ok=True);shutil.copytree(previous['game'],plan['game'],dirs_exist_ok=True)
saved_plan=plan
# Reuse the established closed fit and extracted straps, stopping before morph authoring.
code=(ROOT/'scripts/author_opening_book_v24.py').read_text().split("reading=ROOT/")[0];code=code.replace("boneposes.append({n:rootinv@w[n] for n in ('page_r','page_l')})","boneposes.append({n:rootinv@w[n] for n in sj})");code=code.replace('stationary=[False]*len(poses[0])','stationary=[False]*len(poses[0]);book_groups=[None]*len(poses[0])').replace('stationary.append(not opening)','stationary.append(not opening);book_groups.append(page)');exec(code,globals());plan=saved_plan;CONTENT=Path(plan['content']);names=[j.name for j in model['jointList']];pillow=next(j for j in model['jointList'] if j.name=='pillow_1');mapping={n:'iv_book27_'+n for n in snames if n in sj};newindices={}
for original,newname in mapping.items():
 t=book.add_element(newname,'DmeTransform');t['position']=dm.Vector3([0.,0.,0.]);t['orientation']=dm.Quaternion([0.,0.,0.,1.]);j=book.add_element(newname,'DmeJoint');j['transform']=t;j['children']=dm.make_array([],dm.Element);pillow['children'].append(j);newindices[original]=len(model['jointList']);model['jointList'].append(j)
 for state in model['baseStates']:
  bt=book.add_element(newname,'DmeTransform');bt['position']=t['position'];bt['orientation']=t['orientation'];state['transforms'].append(bt)
newskin=[]
for i,oldrow in enumerate(skin):
 if i<len(srcpos):
  row={}
  for idx,weight in zip(sv['blendindices$0'][i*sv['jointCount']:(i+1)*sv['jointCount']],sv['blendweights$0'][i*sv['jointCount']:(i+1)*sv['jointCount']]):
   if weight:idx=newindices.get(snames[idx],P1);row[idx]=row.get(idx,0)+weight
 elif stationary[i]:row=oldrow
 else:row={newindices[book_groups[i]]:1.}
 newskin.append(row)
# The held loop is compact at every state, retaining the original hand contact.
closed=poses[0].copy();closed[np.array(stationary)]=poses[-1][np.array(stationary)];count=len(closed);v['position$0']=dm.make_array([dm.Vector3(p.tolist()) for p in closed],dm.Vector3);v['normal$0']=dm.make_array([dm.Vector3(n.tolist()) for n in normposes[0]],dm.Vector3);v['texcoord$0']=dm.make_array([dm.Vector2(list(t)) for t in uv],dm.Vector2)
for field in ('position$0','normal$0','texcoord$0'):v[field+'Indices']=dm.make_array(list(range(count)),int)
v['jointCount']=4;v['blendindices$0']=dm.make_array([list(row)[k] if k<len(row) else 0 for row in newskin for k in range(4)],int);v['blendweights$0']=dm.make_array([list(row.values())[k] if k<len(row) else 0. for row in newskin for k in range(4)],float)
for field in ('tangent$0','tangent$0Indices'):
 if field in v:del v[field]
if 'tangent$0' in v['vertexFormat']:v['vertexFormat'].remove('tangent$0')
sets=[]
for i,matname in enumerate(['models/invoker_rem/invoker_kid_book.vmat','models/invoker_rem/case_straps22.vmat','models/invoker_rem/case_buckles22.vmat']):
 fs=book.add_element('book27_faces_'+str(i),'DmeFaceSet');mat=book.add_element(matname,'DmeMaterial');mat['mtlName']=matname;fs['material']=mat;fs['faces']=dm.make_array(faces[i],int);sets.append(fs)
mesh['faceSets']=dm.make_array(sets,dm.Element);target=CONTENT/plan['native_case_dmx'];target.parent.mkdir(parents=True,exist_ok=True);book.write(str(target),'binary',9)
# Convert the source book's own bind frame to the runtime pillow_1 frame.
g=json.loads((ROOT/'assets/compiled_review/v26_open_book.gltf').read_text());sk=g['skins'][-1];ji=next(i for i,n in enumerate(sk['joints']) if g['nodes'][n]['name']=='pillow_1');a=g['accessors'][sk['inverseBindMatrices']];bv=g['bufferViews'][a['bufferView']];blob=(ROOT/'assets/compiled_review'/g['buffers'][bv['buffer']]['uri']).read_bytes();offset=bv.get('byteOffset',0)+a.get('byteOffset',0)+ji*64;ibm=np.array(struct.unpack_from('<16f',blob,offset)).reshape(4,4).T
def rot4(axis,angle):
 m=np.eye(4);m[:3,:3]=R.from_euler(axis,angle,degrees=True).as_matrix();return m
B=ibm@rot4('x',-90)@rot4('z',-90);inverseB=np.linalg.inv(B);H=np.array(json.loads((ROOT/'config/v24_reading_fit.json').read_text())['native_rest_correction']);factor=np.cbrt(np.linalg.det(H[:3,:3]));turn=R.from_matrix(H[:3,:3]/factor);pivot=poses[0][:len(srcpos)].mean(0);shift=(H@np.r_[pivot,1])[:3]-pivot;frames=[]
for k in range(9):
 u=k/8;rotation=Slerp([0,1],R.concatenate([R.identity(),turn]))([u])[0].as_matrix();ratio=1+(factor-1)*u;sourcecenter=poses[k][:len(srcpos)].mean(0);desired=(sourcecenter-pivot)@(rotation*ratio).T+pivot+shift*u;root=np.eye(4);root[:3,:3]=rotation;root[:3,3]=desired-rotation@sourcecenter;out=[]
 for name in mapping:
  delta=root@F@boneposes[k][name]@np.linalg.inv(boneposes[0][name])@invF;delta[:3,3]*=.0254;local=B@delta@inverseB;assert abs(np.linalg.det(local[:3,:3])-1)<1e-5;out.append([*(local[:3,3]/.0254).tolist(),1.,*R.from_matrix(local[:3,:3]).as_quat().tolist()])
 # Let the lifted leaves settle onto their cover during the final quarter,
 # rather than freezing a large page upright in front of the face.
 if k>=6:
  amount=(k-6)/2
  order=list(mapping)
  for i,name in enumerate(order):
   if name in ('root','page_l','page_r'):continue
   rootname='page_r' if name.startswith('page_r') else 'page_l';goal=out[order.index(rootname)];a=np.array(out[i]);b=np.array(goal);a[:3]=a[:3]*(1-amount)+b[:3]*amount;a[4:8]=Slerp([0,1],R.from_quat([a[4:8],b[4:8]]))([amount])[0].as_quat();out[i]=a.tolist()
 frames.append(out)
text=(CONTENT/plan['hero_model']).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children'];next(n for n in nodes if n['_class']=='RenderMeshList')['children'][-1]['filename']=plan['native_case_dmx'];attachments=next(n for n in nodes if n['_class']=='AttachmentList')['children'];attachments.append({'_class':'Attachment','name':'iv_book_clock27','parent_bone':'tail_8','relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.],'weight':1.,'ignore_rotation':False})
data=json.loads((ROOT/'reports/v24_model.json').read_text());guide=data['m_modelSkeleton'];idx=guide['m_boneName'].index('tail_8');origin=guide['m_bonePosParent'][idx];slaves=[{'m_nBoneHash':token(n),'m_flWeight':1.,'m_qBaseOrientation':[0.,0.,0.,1.],'m_vBasePosition':[0.,0.,0.]} for n in mapping.values()];targetnode={'m_nBoneHash':token('iv_book_clock27'),'m_bIsAttachment':True,'m_flWeight':1.,'m_vOffset':[0.,0.,0.],'m_qOffset':[0.,0.,0.,1.]};inputs=[]
for z,k in [(0,0),(20,0)]+[(40+k,k) for k in range(9)]:inputs.append({'m_inputValue':[origin[0],origin[1],float(z)],'m_outputTransformList':frames[k]})
constraint={'_class':'AnimConstraintPoseSpaceBone','m_name':'persona_book_skeletal_open27','m_vUpVector':[0.,0.,0.],'m_slaves':slaves,'m_targets':[targetnode],'m_eRbfType':3,'m_flFalloff':1.,'m_inputList':inputs};constraint_nodes=next(n for n in nodes if n['_class']=='AnimConstraintList')['children']
# Establish native procedural-bone flags and a closed carry frame before the
# sampled pose-space layer. This compiler does not flag pass-through slaves.
for name in mapping.values():constraint_nodes.append({'_class':'AnimConstraintParent','name':name+'_closed_carry','children':[{'_class':'AnimConstraintSlave','parent_bone':name,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'pillow_1','weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]}]})
constraint_nodes.append(constraint);out=text.splitlines()[0]+'\n'+serialize(doc)+'\n';out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out);(CONTENT/plan['hero_model']).write_text(out)
(ROOT/'config/runtime_v27_plan.json').write_text(json.dumps(plan,indent=2));(ROOT/'config/v27_skeletal_book.json').write_text(json.dumps({'mapping':mapping,'frames':frames,'constraint':constraint,'page_source_frames':[57,75],'no_book_morphs':True,'fixed_book_size_during_opening':True,'original_page_skin_weights':True,'compiled_book_bind_conversion':B.tolist()},indent=2));print('AUTHORED',len(mapping),'book render bones; native page skin; no book flex targets')
