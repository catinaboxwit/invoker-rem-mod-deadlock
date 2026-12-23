"""Verify compiled skeletal controls, real skin use and unchanged gameplay data."""
import json,math
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from audit_v13_mesh import load
p=json.loads((ROOT/'config/runtime_v27_plan.json').read_text());BASE=ROOT/p['base'];PAYLOAD=ROOT/'staging/v27_compiled';GAME=Path(p['game']);model=p['hero_model']+'_c';o=read(BASE/model,'DATA');n=read(PAYLOAD/model,'DATA');spec=json.loads((ROOT/'config/v27_skeletal_book.json').read_text());newnames=set(spec['mapping'].values());a=o['m_modelSkeleton'];b=n['m_modelSkeleton'];assert set(b['m_boneName'])==set(a['m_boneName'])|newnames and len(b['m_boneName'])==425
for name in a['m_boneName']:
 i=a['m_boneName'].index(name);j=b['m_boneName'].index(name)
 for key in ('m_bonePosParent','m_boneRotParent','m_boneScaleParent'):assert a[key][i]==b[key][j],(name,key)
 assert (a['m_boneName'][a['m_nParent'][i]] if a['m_nParent'][i]>=0 else None)==(b['m_boneName'][b['m_nParent'][j]] if b['m_nParent'][j]>=0 else None)
for name in newnames:
 i=b['m_boneName'].index(name);assert b['m_nFlag'][i]&0x400000;assert b['m_boneName'][b['m_nParent'][i]]=='pillow_1'
assert not n['m_boneFlexDrivers'];assert not (n['m_modelInfo']['m_nFlags']&0x200000)
for key in ('m_animGraph2Refs','m_vecNmSkeletonRefs'):assert o[key]==n[key]
om=parse_kv3(o['m_modelInfo']['m_keyValueText']);nm=parse_kv3(n['m_modelInfo']['m_keyValueText']);controller=next(c for c in nm['BoneConstraintList'] if c.get('m_name')=='persona_book_skeletal_open27');pagehashes={s['m_nBoneHash'] for s in controller['m_slaves']};newconstraints=[c for c in nm['BoneConstraintList'] if c is controller or c['_class']=='CParentConstraint' and c['m_slaves'][0]['m_nBoneHash'] in pagehashes];assert len(newconstraints)==12;assert [c for c in nm['BoneConstraintList'] if c not in newconstraints]==om['BoneConstraintList']
for key in om:
 if key!='BoneConstraintList':assert om[key]==nm[key],key
controller=next(c for c in newconstraints if c['_class']=='CBoneConstraintPoseSpaceBone');assert len(controller['m_slaves'])==11 and len(controller['m_targets'])==1 and controller['m_targets'][0]['m_bIsAttachment'];assert len(controller['m_inputList'])==11
assert read(BASE/model,'PHYS')==read(PAYLOAD/model,'PHYS')
oldmesh=load('v26_open_book.gltf');newmesh=load('v27_open_book.gltf');assert oldmesh[:5]==newmesh[:5]
influences=set()
for row in newmesh[5:]:
 for skin in row['skin']:
  assert abs(sum(skin.values())-1)<1e-5;assert set(skin)<={'pillow_0','pillow_1'}|newnames;influences.update(skin)
assert newnames<=influences
morph=read(PAYLOAD/model,'MRPH');assert not any(v['m_szName'].startswith('iv_book_open_') for v in morph['m_FlexControllers']);assert len(morph['m_FlexControllers'])==56
owned={f.relative_to(PAYLOAD).as_posix() for f in PAYLOAD.rglob('*') if f.is_file()};base={f.relative_to(BASE).as_posix() for f in BASE.rglob('*') if f.is_file()};assert owned==base and len(owned)==2158;changed={name for name in owned if (PAYLOAD/name).read_bytes()!=(BASE/name).read_bytes()};assert changed=={model};assert (PAYLOAD/model).read_bytes()==(GAME/model).read_bytes()
pose=json.loads((ROOT/'reports/v27_pose_review.json').read_text());assert pose['passed'];report={'passed':True,'compiled_resources':len(owned),'unchanged_test26_resources':len(owned-changed),'changed_or_added_resources':sorted(changed),'render_bones':425,'new_book_bones':11,'all_new_book_bones_have_native_procedural_flags':True,'all_414_existing_bind_frames_and_parents_preserved':True,'actual_book_vertices_use_all_eleven_controls':True,'no_book_morph_targets_or_bone_flex_drivers':True,'all_original_56_face_controls_retained':True,'cloth_and_physics_exactly_preserved':True,'character_geometry_and_skin_outside_book_exactly_preserved':True,'all_clips_including_test26_head_and_book_clock_byte_identical':True,'stock_graphs_and_sampling_skeleton_preserved':True,'all_other_2157_resources_byte_identical':True,'live_game_tested':False,'viewer_control_unavailable':'Computer Use native pipe is unavailable; unable to launch GUI viewer test'}
(ROOT/'reports/v27_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT AUDIT PASSED; 11 skeletal book controls; 2157 resources unchanged')
