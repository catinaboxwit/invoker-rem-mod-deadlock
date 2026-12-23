import copy,json
from pathlib import Path
from runtime_common import ROOT,walk
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
p=json.loads((ROOT/'config/runtime_v39_plan.json').read_text());payload=ROOT/'staging/v39_compiled';base=ROOT/p['base'];ref=ROOT/'assets/v39_reference/deadlock'
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert previous<=owned
changed={n for n in owned if n not in previous or (payload/n).read_bytes()!=(base/n).read_bytes()}
expected={n+'_c' for n in p['seeds']}|{'models/invoker_rem/pages39/octarine_core_purple_vmat_g_tambientocclusion_b793e607.vtex_c','models/invoker_rem/pages39/octarine_core_purple_vmat_g_tselfillummask_e4348baa.vtex_c'}
assert changed==expected,(changed-expected,expected-changed)
patch=json.loads((ROOT/'reports/v39_native_particle_patch.json').read_text());assert patch['passed'];renderer=patch['page_renderer'];assert renderer['m_bAnimated'] and renderer['m_bForceLoopingAnimation'] and renderer['m_SequenceName']=='page_flutter39'
for name in p['feather_particles']:
 a=read(ref/(name+'_c'),'DATA');b=read(payload/(name+'_c'),'DATA');expecteddata=copy.deepcopy(a);count=0
 for i,row in enumerate(a['m_Renderers']):
  if any(isinstance(v,str) and v.endswith('/feather_01.vtex') for node in walk(row) for v in node.values()):expecteddata['m_Renderers'][i]=renderer;count+=1
 assert count==1 and b==expecteddata,name
 old=dict(blocks((ref/(name+'_c')).read_bytes())[1]);new=dict(blocks((payload/(name+'_c')).read_bytes())[1]);assert set(old)==set(new)
 for tag in old:
  if tag not in (b'DATA',b'RERL'):assert old[tag]==new[tag],(name,tag)
for name in p['core_color_particles']:
 a=read(ref/(name+'_c'),'DATA');b=read(payload/(name+'_c'),'DATA');expecteddata=copy.deepcopy(a);count=0
 for node in walk(expecteddata):
  for k,v in list(node.items()):
   if k in ('m_ConstantColor','m_ColorMin','m_ColorMax','m_ColorFade') and isinstance(v,list) and len(v) in (3,4):node[k]=[round(c*max(v[:3])/255) for c in p['purple_rgb']]+v[3:];count+=1
 if not count:expecteddata['m_ConstantColor']=[255,255,255,255]
 assert b==expecteddata,name
 old=dict(blocks((ref/(name+'_c')).read_bytes())[1]);new=dict(blocks((payload/(name+'_c')).read_bytes())[1]);assert set(old)==set(new)
 for tag in old:
  if tag!=b'DATA':assert old[tag]==new[tag],(name,tag)
container=p['container_model']+'_c';native=ROOT/'assets/v34_reference/deadlock'/container;a=read(native,'DATA');b=read(payload/container,'DATA')
for key in ('m_boneName','m_nParent','m_nFlag','m_bonePosParent','m_boneRotParent','m_boneScaleParent'):assert a['m_modelSkeleton'][key]==b['m_modelSkeleton'][key]
assert dict(blocks(native.read_bytes())[1])[b'PHYS']==dict(blocks((payload/container).read_bytes())[1])[b'PHYS']
mat=read(payload/(p['purple_core_material']+'_c'),'DATA');assert any(n.get('m_name')=='F_SELF_ILLUM' and n.get('m_nValue')==1 for n in walk(mat)),mat
pose=json.loads((ROOT/'reports/v39_pose_review.json').read_text());assert pose['passed'] and pose['loop_seam_error_m']==0 and pose['maximum_octarine_geometry_difference_from_test35_m']==0
report={'passed':True,'compiled_resources':len(owned),'changed_or_added_resources':sorted(changed),'unchanged_test38_resources':len(owned-changed),'native_feather_motion_and_nonrenderer_fields_exact':True,'core_only_color_changes':True,'native_container_skeleton_and_collision_preserved':True,'compiled_page_skin_animation_and_loop_passed':True,'compiled_core_self_illumination_enabled':True,'live_game_tested':False}
(ROOT/'reports/v39_content_audit.json').write_text(json.dumps(report,indent=2));print('CONTENT PASSED',len(owned),'resources;',len(changed),'changed;',len(owned-changed),'identical')
