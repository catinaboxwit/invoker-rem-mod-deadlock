"""Check native container contracts and exact preservation of Test.34."""
import copy,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from audit_v13_mesh import load
from v23_native import dm
p=json.loads((ROOT/'config/runtime_v35_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/'staging/v35_compiled';model=p['container_model']+'_c';native=ROOT/'assets/v34_reference/deadlock'/model;old=read(native,'DATA');new=read(payload/model,'DATA')
for k in ('m_boneName','m_nParent','m_nFlag','m_bonePosParent','m_boneRotParent','m_boneScaleParent'):assert old['m_modelSkeleton'][k]==new['m_modelSkeleton'][k],k
assert old['m_modelInfo']==new['m_modelInfo'];assert next(d for t,d in blocks(native.read_bytes())[1] if t==b'PHYS')==next(d for t,d in blocks((payload/model).read_bytes())[1] if t==b'PHYS')
for k in ('m_refLODGroupMasks','m_lodGroupSwitchDistances','m_boneFlexDrivers','m_animGraph2Refs','m_vecNmSkeletonRefs'):
 if k in old:assert old[k]==new[k],k
doc=dm.load(str(Path(p['content'])/'models/invoker_rem/octarine35/octarine_core.dmx'));vertex=next(e for e in doc.elements if e.type=='DmeMesh')['currentState'];expected=Rotation.from_quat(new['m_modelSkeleton']['m_boneRotParent'][0]).inv().apply(np.array([list(v) for v in vertex['position$0']]))*.0254;actual=np.array(load('v35_octarine_core.gltf')[0]['positions']);error=max(float(cKDTree(expected).query(actual)[0].max()),float(cKDTree(actual).query(expected)[0].max()));assert error<.00001,error
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};before={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert before<=owned
for n in before:assert (base/n).read_bytes()==(payload/n).read_bytes(),n
added=owned-before;assert len(added)==5 and model in added;assert all('octarine35/' in n or n==model for n in added);assert not any(n.startswith('scripts/') or n.endswith(('.vnmclip_c','.vnmgraph_c','.vnmskel_c')) for n in added)
pose=json.loads((ROOT/'reports/v35_pose_review.json').read_text());assert pose['passed'];report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(added),'unchanged_test34_resources':len(before),'native_joint1_bind_parent_flags_scale_and_model_info_identical':True,'native_collision_phys_bytes_identical':True,'native_lod_switches_and_slots_preserved':True,'maximum_compiled_surface_difference_from_fitted_dota_component_m':error,'all_test34_resources_byte_identical':True,'no_gameplay_table_graph_animation_or_code_changes':True,'original_runtime_entity_drives_scale_visibility_growth':True,'growth_and_attachment_in_game_unverified':True,'shared_model_changes_containers_on_all_heroes':True,'live_game_tested':False};(ROOT/'reports/v35_content_audit.json').write_text(json.dumps(report,indent=2));print('OCTARINE CONTENT AUDIT PASSED',len(added),'new;',len(before),'identical; surface error',error)
