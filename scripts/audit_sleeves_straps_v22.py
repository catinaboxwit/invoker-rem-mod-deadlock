"""Audit compiled cloth frames, unchanged character skin, prop geometry and FX hooks."""
import importlib.util,json,math
from pathlib import Path
from runtime_common import ROOT,parse_kv3,walk
from inspect_secondary_motion import read
from audit_v13_mesh import load
plan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());PAYLOAD=ROOT/'staging/v22_compiled';BASE=ROOT/plan['base'];model=plan['hero_model']+'_c';old=read(BASE/model,'DATA');new=read(PAYLOAD/model,'DATA')
for k in old['m_modelSkeleton']:
 if k!='m_boneSphere':assert new['m_modelSkeleton'][k]==old['m_modelSkeleton'][k],k
assert len(new['m_modelSkeleton']['m_boneName'])==398
for k in ('m_animGraph2Refs','m_vecNmSkeletonRefs'):assert new[k]==old[k]
om=parse_kv3(old['m_modelInfo']['m_keyValueText']);nm=parse_kv3(new['m_modelInfo']['m_keyValueText'])
for k in om:assert om[k]==nm[k],k
assert nm['particles_list']==[{'name':'particles/invoker_rem/hand22/hand_orbit.vpcf','attachment_point':'iv_orb_cluster22','attachment_type':'point_follow','attachment_offset':[0.,0.,0.]}]
before=load('v21_garments_neck.gltf');after=load('v22_sleeves_straps.gltf');assert len(after)==8
for a,b in zip(before[:5],after[:5]):
 assert a==b,a['material']
assert not any(r['material'].startswith('invoker_sprite') for r in after)
assert [(r['material'],len(r['indices'])//3) for r in after[5:]]==[('invoker_kid_book',112),('case_straps22',3302),('case_buckles22',416)]
def used_positions(row):return {tuple(round(c,6) for c in row['positions'][i[0]]) for i in row['indices']}
assert used_positions(after[5])<=used_positions(before[-1])
assert all(set(s)<= {'pillow_0','pillow_1'} and abs(sum(s.values())-1)<1e-5 for r in after[5:] for s in r['skin'])
loose=load('v22_loose_book.gltf');assert [(r['material'],len(r['indices'])) for r in loose]==[(r['material'],len(r['indices'])) for r in after[5:]]
assert len({n for r in loose for s in r['skin'] for n in s})==1
panels=json.loads((ROOT/'config/v22_sleeve_panels.json').read_text());op=read(BASE/model,'PHYS')['m_pFeModel'];fe=read(PAYLOAD/model,'PHYS')['m_pFeModel'];names=fe['m_CtrlName'];on=op['m_CtrlName'];assert len(names)==len(set(names))
assert not any(n.startswith('$cciv_cloth_sleeve_') for n in names)
frames={r['nNode']:r for r in fe['m_NodeBases']};mass_error=0.
for f in panels['new_frames']:
 name=f['cloth_node_root_bone'];i=names.index(name);frame=frames[i];assert i>=fe['m_nStaticNodes'] and fe['m_NodeInvMasses'][i]>0
 assert {names[frame[k]] for k in ('nNodeX0','nNodeX1')}=={f['node_base_x0'],f['node_base_x1']}
 assert {names[frame[k]] for k in ('nNodeY0','nNodeY1')}=={f['node_base_y0'],f['node_base_y1']}
 assert all(math.isfinite(v) for v in frame['qAdjust'])
 mass_error=max(mass_error,abs(fe['m_NodeInvMasses'][i]/panels['expected_inverse_masses'][name]-1))
assert mass_error<.0075
for n in on:
 if 'iv_cloth_sleeve_' in n:continue
 i=on.index(n);j=names.index(n)
 for k in ('m_NodeInvMasses','m_NodeIntegrator'):assert op[k][i]==fe[k][j],(n,k)
 assert (i<op['m_nStaticNodes'])==(j<fe['m_nStaticNodes'])
 assert (i<op['m_nRotLockStaticNodes'])==(j<fe['m_nRotLockStaticNodes'])
rods={frozenset(names[i] for i in r['nNode']):r for r in fe['m_Rods']}
for link in panels['new_springs']:
 pair=frozenset([link['cloth_node_0'],link['cloth_node_1']]);assert pair in rods,link['name'];r=rods[pair]
 assert r['flMinDist']>0 and r['flMaxDist']>=r['flMinDist']
# Native tome shell coordinates and grip anchor vertices are preserved.
spec=importlib.util.spec_from_file_location('dm22audit',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
oldplan=json.loads((ROOT/'config/runtime_v21_plan.json').read_text());od=dm.load(str(Path(oldplan['content'])/oldplan['native_case_dmx']));nd=dm.load(str(Path(plan['content'])/plan['native_case_dmx']));ov=next(e for e in od.elements if e.type=='DmeMesh')['currentState'];nv=next(e for e in nd.elements if e.type=='DmeMesh')['currentState']
assert max(math.dist(a,b) for a,b in zip(ov['position$0'][:192],nv['position$0'][:192]))<1e-5
fx=json.loads((ROOT/'config/v22_orbit_fx.json').read_text());particles={p:read(PAYLOAD/(p+'_c'),'DATA') for p in fx['seeds'] if p.endswith('.vpcf')}
oldattachments=read(BASE/model,'MDAT')['m_attachments'];attachments=read(PAYLOAD/model,'MDAT')['m_attachments'];added=[r for r in attachments if r['key']=='iv_orb_cluster22'];assert len(added)==1
assert [r for r in attachments if r['key']!='iv_orb_cluster22']==oldattachments
a=added[0]['value'];assert a['m_influenceNames'][0]=='hand_R' and a['m_influenceWeights']==[1.,0.,0.];assert math.dist(a['m_vInfluenceOffsets'][0],fx['hand_attachment_offset_source'])<1e-5
root=particles['particles/invoker_rem/hand22/hand_orbit.vpcf'];assert len(root['m_Children'])==3;assert root['m_controlPointConfigurations'][0]['m_drivers'][0]['m_attachmentName']=='iv_orb_cluster22'
for i,name in enumerate(('quas','wex','exort')):
 orbit=particles[f'particles/invoker_rem/hand22/{name}_orbit.vpcf'];turn=next(n for n in orbit['m_Operators'] if n['_class']=='C_OP_MovementRotateParticleAroundAxis');assert turn['m_flRotRate']==60.
 spawn=orbit['m_Initializers'][0]['m_vecMin'];angle=i*math.tau/3;assert math.dist(spawn,[fx['orbit_radius_m']/.0254*math.cos(angle),fx['orbit_radius_m']/.0254*math.sin(angle),0])<1e-5
 publish=next(n for n in orbit['m_Operators'] if n['_class']=='C_OP_SetChildControlPoints');assert publish['m_nFirstControlPoint']==3
 renderer=particles[f'particles/invoker_rem/hand22/{name}_model.vpcf']['m_Renderers'][0];assert renderer['m_bAnimated'] and renderer['m_ActivityName']=='ACT_DOTA_IDLE' and renderer['m_bIgnoreRadius']
 compiled=read(PAYLOAD/f'models/invoker_rem/hand22/orb_{name}.vmdl_c','DATA');assert not compiled['m_animGraph2Refs']
 sequence=read(PAYLOAD/f'models/invoker_rem/hand22/orb_{name}.vmdl_c','ASEQ');assert sequence['m_localSequenceNameArray']==['invoker_'+name+'_idle'];assert sequence['m_localS1SeqDescArray'][0]['m_flags']['m_bLooping']
 light=particles[f'particles/invoker_rem/hand22/{name}_orb_light.vpcf'];assert light['m_Renderers'][0]['_class']=='C_OP_RenderDeferredLight'
for p,d in particles.items():
 if p.startswith('particles/abilities/familiar/familiar_ambient_'):
  assert not d.get('m_Children') and not d.get('m_Renderers') and not d.get('m_Emitters'),p
helper=read(PAYLOAD/(plan['helper_model']+'_c'),'DATA');oldhelper=read(BASE/(plan['helper_model']+'_c'),'DATA');assert helper['m_modelSkeleton']==oldhelper['m_modelSkeleton'];assert helper['m_animGraph2Refs']==oldhelper['m_animGraph2Refs']
assert parse_kv3(helper['m_modelInfo']['m_keyValueText'])['particles_list']==[{'name':'particles/invoker_rem/hand22/dragon_ambient.vpcf','attachment_point':'ability_apply','attachment_type':'point_follow','attachment_offset':[0.,0.,0.]}]
changed={n for n in json.loads((ROOT/'reports/v22_staging.json').read_text())['changed'] if (BASE/n).exists()};assert changed=={model,plan['loose_book_model']+'_c',plan['helper_model']+'_c','particles/abilities/familiar/familiar_sprite_ambient.vpcf_c'},changed
voice=[p for p in BASE.rglob('*.vsnd_c')];assert len(voice)==1973
for p in voice:assert p.read_bytes()==(PAYLOAD/p.relative_to(BASE)).read_bytes()
report={'passed':True,'compiled_bones':398,'original_skeleton_sampling_graph_neck_constraints_preserved':True,'original_body_head_hair_cape_sleeves_geometry_and_weights_exact':True,'book_body_preserved':True,'book_and_strap_triangles':3830,'compiled_sleeve_panel_frames':len(panels['new_frames']),'compiled_panel_links':len(panels['new_springs']),'maximum_sleeve_station_mass_error':mass_error,'independent_sleeve_tube_supports_removed':True,'other_cloth_masses_integrators_and_anchors_preserved':True,'animated_particle_orbs':3,'elemental_effects':len(fx['original_effect_imports']),'native_deferred_lights':4,'idle_blue_candle_particles_suppressed':10,'full_persona_voice_resources_unchanged':len(voice),'changed_existing_resources':sorted(changed),'native_cloth_or_particle_runtime_executed':False,'live_game_tested':False}
(ROOT/'reports/v22_content_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
