"""20% smaller book and camera-aim following overhead orb faces."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,hierarchy,worlds,transform
from cloth_pose46 import Gltf
from kv3_resource_writer import blocks
from book_orientation_v44 import metadata_string
old=json.loads((ROOT/'config/runtime_v51_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.52-smaller-book-camera-orbs',base='staging/v51_compiled',payload='staging/v52_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_bookgaze52'),game=str(sdk/'game/citadel_addons/invoker_rem_bookgaze52'),native_case_dmx='models/invoker_rem/bookgaze52/book_small.dmx');src=Path(old['content']);content=Path(p['content']);content.mkdir(parents=True,exist_ok=True);text=(src/old['hero_model']).read_text();doc=parse_kv3(text)
def copyrefs(d,source):
 for n in walk(d):
  for val in n.values():
   if isinstance(val,str) and len(val)<240 and (source/val).is_file():
    out=content/val;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/val,out)
def write(path,d,header):
 out=content/path;out.parent.mkdir(parents=True,exist_ok=True);raw=header+'\n'+serialize(d)+'\n';raw=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',raw);raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);out.write_text(raw)
copyrefs(doc,src)
# Scale the skinned book's bind-local vertices around the pillow grip, and
# scale every pose-space translation by the same factor. RBF scale fields
# are not relied on; this preserves the opening rotation and strap fit.
d=dm.load(str(src/old['native_case_dmx']));model=next(e for e in d.elements if e.type=='DmeModel');j,pa=hierarchy(model);w=worlds(j,pa);pivots=[];compiled=Gltf(ROOT/'assets/compiled_review/v51_garments.gltf');compiled_pivot=compiled.rest[compiled.names['pillow_1'],:3,3];raw_pivot=compiled_pivot[[2,0,1]]/.0254
for mesh in [e for e in d.elements if e.type=='DmeMesh']:
 dag=next(e for e in d.elements if e.type=='DmeDag' and e.get('shape')==mesh);pivot=raw_pivot.copy();v=mesh['currentState'];points=np.array(v['position$0']);jns=[x.name for x in model['jointList']];bi=np.array(v['blendindices$0']).reshape(-1,4);bw=np.array(v['blendweights$0']).reshape(-1,4);grip=np.sum(np.where(np.array(jns)[bi]=='pillow_0',bw,0),axis=1);scale=.8+.2*grip;points=pivot+scale[:,None]*(points-pivot);v['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in points],dm.Vector3);pivots.append(pivot.tolist())
out=content/p['native_case_dmx'];out.parent.mkdir(parents=True,exist_ok=True);d.write(str(out),'binary',9);render=next(n for n in doc['rootNode']['children'] if n['_class']=='RenderMeshList')['children'];next(n for n in render if n.get('filename')==old['native_case_dmx'])['filename']=p['native_case_dmx']
meta=parse_kv3(metadata_string(dict(blocks((ROOT/p['base']/(p['hero_model']+'_c')).read_bytes())[1])[b'DATA']));driver=copy.deepcopy(next(c for c in meta['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27'))
for sample in driver['m_inputList']:
 for t in sample['m_outputTransformList']:t[:3]=[x*.8 for x in t[:3]]
cs=next(n for n in doc['rootNode']['children'] if n['_class']=='AnimConstraintList')['children'];i=next(i for i,c in enumerate(cs) if c.get('m_name')==driver['m_name']);source_driver=copy.deepcopy(driver);source_driver['_class']=cs[i]['_class'];cs[i]=source_driver;write(p['hero_model'],doc,text.splitlines()[0])
# Match the independent dropped/thrown book visually, retaining its stock
# attachment and existing hitbox definitions.
looseplan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());lsrc=Path(looseplan['content']);lt=(lsrc/p['loose_book_model']).read_text();ldoc=parse_kv3(lt);copyrefs(ldoc,lsrc);ld=dm.load(str(lsrc/looseplan['loose_book_dmx']));ld.allow_random_ids=True
for e in ld.elements:
 if e.type=='DmeTransform':e['position']=dm.Vector3([float(v)*.8 for v in e['position']])
 if 'position$0' in e:e['position$0']=dm.make_array([dm.Vector3([float(x)*.8 for x in v]) for v in e['position$0']],dm.Vector3)
loosefile='models/invoker_rem/bookgaze52/book_small_loose.dmx';out=content/loosefile;out.parent.mkdir(parents=True,exist_ok=True);ld.write(str(out),'binary',9);next(n for n in next(n for n in ldoc['rootNode']['children'] if n['_class']=='RenderMeshList')['children'])['filename']=loosefile;write(p['loose_book_model'],ldoc,lt.splitlines()[0])
# Native camera-position input drives the user-confirmed viewer-facing gaze.
# Both temporal lag and hand/reading blending use quaternion interpolation
# to avoid zero-direction snaps during opposite-facing transitions.
fxsrc=Path(json.loads((ROOT/'config/runtime_v42_plan.json').read_text())['content']);particles=[]
literal=lambda v:{'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':v}
state=lambda lo,hi:{'m_nType':'PF_TYPE_CONTROL_POINT_COMPONENT','m_nControlPoint':15,'m_nVectorComponent':0,'m_nMapType':'PF_MAP_TYPE_REMAP','m_flInput0':0.,'m_flInput1':1.,'m_flOutput0':lo,'m_flOutput1':hi}
for orb in ('quas','wex','exort'):
 path=f'particles/invoker_rem/reading36/{orb}_model.vpcf';raw=(fxsrc/path).read_text();fx=parse_kv3(raw);fx.setdefault('m_PreEmissionOperators',[]).extend([
 {'_class':'C_OP_SetControlPointToVectorExpression','m_nOutputCP':30,'m_nExpression':'VECTOR_EXPRESSION_ADD','m_vInput1':{'m_nType':'PVEC_TYPE_CLOSEST_CAMERA_POSITION'},'m_vInput2':{'m_nType':'PVEC_TYPE_LITERAL','m_vLiteralValue':[0.,0.,0.]}},
 {'_class':'C_OP_SetControlPointToVectorExpression','m_nOutputCP':31,'m_nExpression':'VECTOR_EXPRESSION_ADD','m_vInput1':{'m_nType':'PVEC_TYPE_CP_VALUE','m_nControlPoint':3},'m_vInput2':{'m_nType':'PVEC_TYPE_LITERAL','m_vLiteralValue':[0.,0.,0.]}},
 {'_class':'C_OP_SetCPOrientationToPointAtCP','m_nInputCP':30,'m_nOutputCP':31,'m_bPointAway':False,'m_b2DOrientation':False,'m_bAvoidSingularity':False,'m_flInterpolation':literal(.10)},
 {'_class':'C_OP_SetControlPointToVectorExpression','m_nOutputCP':33,'m_nExpression':'VECTOR_EXPRESSION_ADD','m_vInput1':{'m_nType':'PVEC_TYPE_CP_VALUE','m_nControlPoint':18},'m_vInput2':{'m_nType':'PVEC_TYPE_LITERAL','m_vLiteralValue':[0.,0.,0.]}},
 {'_class':'C_OP_SetCPOrientationToPointAtCP','m_nInputCP':19,'m_nOutputCP':33,'m_bPointAway':False,'m_b2DOrientation':False,'m_bAvoidSingularity':False,'m_flInterpolation':literal(1.)},
 {'_class':'C_OP_SetControlPointOrientation','m_nCP':34,'m_nHeadLocation':33,'m_bUseWorldLocation':False,'m_bSetOnce':False,'m_vecRotation':[0.,0.,0.],'m_flInterpolation':literal(1.)},
 {'_class':'C_OP_SetControlPointOrientation','m_nCP':34,'m_nHeadLocation':31,'m_bUseWorldLocation':False,'m_bSetOnce':False,'m_vecRotation':[0.,0.,0.],'m_flInterpolation':state(0.,1.)},
 {'_class':'C_OP_SetControlPointToVectorExpression','m_nOutputCP':32,'m_nExpression':'VECTOR_EXPRESSION_ADD','m_vInput1':{'m_nType':'PVEC_TYPE_CP_RELATIVE_DIR','m_nControlPoint':34,'m_vCPRelativeDir':[1.,0.,0.]},'m_vInput2':{'m_nType':'PVEC_TYPE_LITERAL','m_vLiteralValue':[0.,0.,0.]}}
])
 normalize,rotation=fx['m_Operators'][-2:];assert normalize['m_nOutputField']==17;normalize['m_vInput1']={'m_nType':'PVEC_TYPE_CP_VALUE','m_nControlPoint':32};rotation['m_vecRotation']['m_FloatComponentZ']=state(0.,90.);write(path,fx,raw.splitlines()[0]);particles.append(path)
p['compile_sources']=[p['hero_model'],p['loose_book_model']]+particles;shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v52_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v52_book_gaze.json').write_text(json.dumps({'book_scale':.8,'book_grip_pivots_source':pivots,'book_driver':driver,'gaze_interpolation_per_step':.10,'gaze_target':'camera position (user-confirmed; faces visible from the default view)','model_face_axis_source':[0.,-1.,0.],'reading_yaw_axis_correction_degrees':90.,'particle_sources':particles,'state_cp':15,'camera_position_cp':30,'smoothed_orientation_cp':31,'blended_orientation_cp':34,'blended_direction_cp':32,'live_game_tested':False},indent=2));print('AUTHORED52: book scale .8; camera-position quaternion gaze; source face -Y corrected +90 yaw')
