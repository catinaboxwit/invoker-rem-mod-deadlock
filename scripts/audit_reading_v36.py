"""Audit compiled Test.36 against delivered Test.35 and its authored surface."""
import copy,json,math
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from audit_v13_mesh import load
from v23_native import dm,R
p=json.loads((ROOT/'config/runtime_v36_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/'staging/v36_compiled';hero=p['hero_model']+'_c';old=read(base/hero,'DATA');new=read(payload/hero,'DATA');a=copy.deepcopy(old);b=copy.deepcopy(new)
om=parse_kv3(a['m_modelInfo'].pop('m_keyValueText'));nm=parse_kv3(b['m_modelInfo'].pop('m_keyValueText'));os=a.pop('m_modelSkeleton');ns=b.pop('m_modelSkeleton')
for k in ('m_remappingTable','m_remappingTableStarts'):a.pop(k);b.pop(k)
assert a==b,'Unexpected change outside constraints/skeleton/remapping'
on=os['m_boneName'];nn=ns['m_boneName'];added=set(nn)-set(on);assert len(on)==425 and len(nn)==510 and len(added)==85
for i,name in enumerate(on):
 j=nn.index(name);op=os['m_nParent'][i];np_=ns['m_nParent'][j];assert (on[op] if op>=0 else None)==(nn[np_] if np_>=0 else None),name
 for k in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent','m_boneSphere'):assert os[k][i]==ns[k][j],(name,k)
 assert ns['m_nFlag'][j]==os['m_nFlag'][i]+(256 if name=='spine_3' else 0),(name,'flag')
for name in added:
 i=nn.index(name);assert nn[ns['m_nParent'][i]]==('head' if name=='iv_orb36_state' else 'pillow_1');assert ns['m_nFlag'][i]&64,'New bone is not procedural'
oldblocks=blocks((base/hero).read_bytes())[1];newblocks=blocks((payload/hero).read_bytes())[1]
# Adding controls can change the compiler's bone-index remapping in vertex
# buffers. Compare the decoded geometry and named skin, rather than indices
# into different skeleton tables.
oldrender=load('v34_open_book.gltf');newrender=load('v36_open_book.gltf')
for x,y in zip(oldrender[:5],newrender[:5]):assert x==y,('Body geometry/skin changed',x['material'])
assert [d for t,d in oldblocks if t==b'PHYS']==[d for t,d in newblocks if t==b'PHYS']
oc=om.pop('BoneConstraintList');nc=nm.pop('BoneConstraintList');original_particles=om.pop('particles_list');updated_particles=nm.pop('particles_list');assert om==nm
assert len(original_particles)==len(updated_particles)==1
expected=copy.deepcopy(original_particles);expected[0]['attachment_point']='iv_orb36_root';assert expected==updated_particles
def key(c):return (c['_class'],c.get('m_name',''),tuple(x['m_nBoneHash'] for x in c.get('m_slaves',[])))
new_bykey={key(c):c for c in nc};head_changes=0
for c in oc:
 if c.get('m_name')=='persona_book_skeletal_open27':continue
 if c['_class']=='CPointConstraint' and c['m_slaves'][0]['m_nBoneHash']==1237665725:
  d=copy.deepcopy(new_bykey[key(c)])
  assert c['m_targets'][0]['m_vOffset']!=d['m_targets'][0]['m_vOffset'];d['m_targets'][0]['m_vOffset']=c['m_targets'][0]['m_vOffset'];head_changes+=1
  assert c==d,('Unexpected constraint change',key(c))
 else:assert c in nc,('Original constraint missing/changed',key(c))
assert head_changes==1 and len(nc)==len(oc)+86
before=next(c for c in oc if c.get('m_name')=='persona_book_skeletal_open27');after=next(c for c in nc if c.get('m_name')=='persona_book_skeletal_open27');assert len(after['m_slaves'])==95 and len(after['m_inputList'])==19;assert after['m_inputList'][0]['m_inputValue'][2]==44.
for sample in before['m_inputList']:
 result=next(s for s in after['m_inputList'] if math.dist(s['m_inputValue'],sample['m_inputValue'])<1e-6)
 for x,y in zip(sample['m_outputTransformList'],result['m_outputTransformList'][:11]):
  assert math.dist(x[:3],y[:3])<1e-5;assert (R.from_quat(x[4:8]).inv()*R.from_quat(y[4:8])).magnitude()<1e-5
state=next(c for c in nc if c.get('m_name')=='persona_reading_orbs36');assert len(state['m_slaves'])==1 and len(state['m_inputList'])==19
# Original combat/FX hitboxes and every old attachment, including muzzle_fx,
# are exact. The added set is used only by invisible guide particles.
md0=read(base/hero,'MDAT');md1=read(payload/hero,'MDAT');assert md1['m_hitboxsets'][:3]==md0['m_hitboxsets'];assert len(md1['m_hitboxsets'])==4
att={a['key']:a['value'] for a in md1['m_attachments']};assert len(att)==len(md0['m_attachments'])+1
for x in md0['m_attachments']:assert x['value']==att[x['key']],x['key']
# Verify original book triangles, normal/UV corners and named skin influences
# directly in the source DMX, including all held-loop triangles.
oldp=json.loads((ROOT/'config/runtime_v35_plan.json').read_text())
def source(path):
 doc=dm.load(str(path));mesh=next(e for e in doc.elements if e.type=='DmeMesh');model=next(e for e in doc.elements if e.type=='DmeModel');return mesh,[j.name for j in model['jointList']]
m0,j0=source(Path(oldp['content'])/oldp['native_case_dmx']);m1,j1=source(Path(p['content'])/p['native_case_dmx'])
def triangles(fs):
 out=[];poly=[]
 for vi in fs['faces']:
  if vi<0:
   out.extend([[poly[0],poly[k],poly[k+1]] for k in range(1,len(poly)-1)]);poly=[]
  else:poly.append(int(vi))
 return out
def corner(mesh,joints,i):
 v=mesh['currentState'];skin={joints[j]:float(w) for j,w in zip(v['blendindices$0'][i*4:i*4+4],v['blendweights$0'][i*4:i*4+4]) if w>0};return tuple(tuple(v[a][v[a+'Indices'][i]]) for a in ('position$0','normal$0','texcoord$0'))+(skin,)
for oldtri,newtri in zip(triangles(m0['faceSets'][0]),triangles(m1['faceSets'][0])):
 for i,j in zip(oldtri,newtri):assert corner(m0,j0,i)==corner(m1,j1,j)
assert len(triangles(m0['faceSets'][0]))==len(triangles(m1['faceSets'][0]))==2044
held=[]
for tri in triangles(m0['faceSets'][1]):
 if any(any(n in ('pillow_0','pillow_1') for n in corner(m0,j0,i)[-1]) for i in tri):held.append(tri)
assert len(held)==1690
for oldtri,newtri in zip(held,triangles(m1['faceSets'][1])[:1690]):
 for i,j in zip(oldtri,newtri):assert corner(m0,j0,i)==corner(m1,j1,j)
fx=json.loads((ROOT/'reports/v36_compiled_fx.json').read_text())['particles'];fxbase='particles/invoker_rem/reading36/';root=fx['particles/invoker_rem/hand22/hand_orbit.vpcf'];assert [c['m_ChildRef'] for c in root['m_Children']]==[fxbase+f'guide_{i}.vpcf' for i in range(5)]+[fxbase+'layout.vpcf']
for i,cp in enumerate((10,11,12,13,16)):
 d=fx[fxbase+f'guide_{i}.vpcf'];assert d['m_nMaxParticles']==1 and d['m_flConstantLifespan']>=100000;init=d['m_Initializers'][0];assert init['m_HitboxSetName']=='iv_orb36_fx' and init['m_nDesiredHitbox']['m_flLiteralValue']==i;assert init['m_vecHitBoxScale']['m_vLiteralValue']==[0.,0.,0.];assert d['m_Operators'][0]['m_bRigid'];assert d['m_Operators'][1]['m_nFirstControlPoint']==cp and d['m_Operators'][1]['m_nSetParent']=='PARTICLE_SET_PARENT_ROOT'
for orb in ('quas','wex','exort'):
 r=fx[fxbase+orb+'_model.vpcf']['m_Renderers'][0];assert r['m_ActivityName']=='ACT_DOTA_IDLE' and r['m_bAnimated'] and r['m_bForceLoopingAnimation'];v=r['m_vecComponentScale'];assert v['m_FloatComponentX']==v['m_FloatComponentY']==v['m_FloatComponentZ'];assert v['m_FloatComponentX']['m_flInput0']==.3
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};baseowned={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert baseowned<=owned
changed={n for n in owned if n not in baseowned or (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={n+'_c' for n in p['seeds']},changed
assert all(not n.endswith(('.vnmclip_c','.vnmgraph_c','.vnmskel_c','.vsnd_c','.vsndevts_c','.vdata_c')) for n in changed)
bookreview=json.loads((ROOT/'reports/v36_book_pose_review.json').read_text());orbreview=json.loads((ROOT/'reports/v36_orb_pose_review.json').read_text());assert bookreview['passed'] and orbreview['passed']
report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test35_resources':len(owned-changed),'original_425_bind_frames_and_parents_preserved':True,'added_render_controls':85,'all_body_head_hair_cape_and_sleeve_positions_indices_and_named_skin_identical':True,'original_book_core_triangles_normals_uvs_and_skin_identical':True,'original_held_loop_triangles_identical':len(held),'hero_cloth_and_collision_PHYS_bytes_identical':True,'all_existing_attachments_and_default_combat_hitboxes_identical':True,'camera_gameplay_parameters_and_projectile_muzzle_unchanged':True,'all_clips_graphs_skeletons_audio_voice_helpers_and_octarine_resources_byte_identical':True,'book_original_key_poses_preserved_with_continuous_rotation_sign_reference':True,'compiled_fx_guides_and_CP_scaling_validated':True,'native_particle_graph_and_physics_executed':False,'live_game_tested':False};(ROOT/'reports/v36_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT AUDIT PASSED',len(owned),'resources;',len(changed),'changed;',len(owned-changed),'identical')
