import hashlib,json
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from surface_match47 import match
p=json.loads((ROOT/'config/runtime_v53_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v52_plan.json').read_text());config=json.loads((ROOT/'config/v53_cape.json').read_text());staging=json.loads((ROOT/'reports/v53_staging.json').read_text());assert staging['passed'];a=dm.load(str(Path(old['content'])/old['hero_dmx']));b=dm.load(str(Path(p['content'])/p['hero_dmx']));meshes=lambda d:{e.name:e for e in d.elements if e.type=='DmeMesh'};am,bm=meshes(a),meshes(b);assert set(am)==set(bm);ribbon=set(config['ribbon_source_ids']);poschanges={}
for name in am:
 av,bv=am[name]['currentState'],bm[name]['currentState'];assert list(av.keys())==list(bv.keys());ap,bp=np.array(av['position$0']),np.array(bv['position$0']);delta=np.linalg.norm(ap-bp,axis=1)*.0254;changed=set(np.flatnonzero(delta>1e-7));poschanges[name]={'changed_positions':len(changed),'max_offset_m':float(delta.max())}
 if name=='Invoker_Shoulder':assert changed<=ribbon and delta.max()<.01201
 else:assert not changed,name
 for key in av.keys():
  if key=='position$0' or (name in ('Invoker_Cape','Invoker_Shoulder') and key=='normal$0'):continue
  assert np.array_equal(np.array(av[key]),np.array(bv[key])),(name,key)
 assert len(am[name]['faceSets'])==len(bm[name]['faceSets'])
 for af,bf in zip(am[name]['faceSets'],bm[name]['faceSets']):assert list(af['faces'])==list(bf['faces'])
assert all(v['opposed_face_normals_after']==0 for v in config['normal_rebuild'].values())
before=json.loads((ROOT/'reports/v52_physics.json').read_text())['m_pFeModel'];after=json.loads((ROOT/'reports/v53_physics.json').read_text())['m_pFeModel'];bn,an=before['m_CtrlName'],after['m_CtrlName'];assert set(bn)==set(an)
assert not any(an[r['nNode']].startswith('iv_cape_surface49_') for r in after['m_NodeBases'])
def normalize(rows,ns):
 def cv(v,key=''):
  if isinstance(v,dict):return {k:cv(x,k) for k,x in v.items()}
  if isinstance(v,list):return [cv(x,key) for x in v]
  if isinstance(v,int) and key.startswith(('nNode','nCtrl')) and 0<=v<len(ns):return ns[v]
  return v
 return sorted(json.dumps(cv(r),sort_keys=True) for r in rows)
assert normalize(before['m_Rods'],bn)==normalize(after['m_Rods'],an)
assert {n:before['m_NodeInvMasses'][i] for i,n in enumerate(bn)}=={n:after['m_NodeInvMasses'][i] for i,n in enumerate(an)}
originalbases=[r for r in before['m_NodeBases'] if not bn[r['nNode']].startswith('iv_cape_surface49_')];assert normalize(originalbases,bn)==normalize(after['m_NodeBases'],an)
# Reconstructed compiled pose samples catch nonfinite skins/broken exports.
g=Gltf(ROOT/'assets/compiled_review/v53_garments.gltf');checks=[]
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','out_of_combat_stand_idle','double_jump','ability_stand_cast'):
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in np.linspace(0,end,5):
  w=g.worlds(clip,t)
  for q in g.primitives:assert np.isfinite(g.pose(q,w)).all(),(clip,t,q['material'])
  checks.append([clip,float(t)])
base=ROOT/p['base'];payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};changed=sorted(n for n in owned if (base/n).read_bytes()!=(payload/n).read_bytes());assert changed==sorted(staging['changed_resources']);report={'passed':True,'source_geometry_changes':poschanges,'normals':config['normal_rebuild'],'all_uv_topology_weights_preserved':True,'compiled_finite_pose_checks':checks,'cape_free_basis_frames_removed':True,'original_non_cape_bases_and_all_rods_masses_preserved_by_name':True,'ribbon_only_guards':config['guard_count'],'changed_resources':changed,'unchanged_resources':len(owned)-len(changed),'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed},'native_game_tested':False};(ROOT/'reports/v53_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT53 PASS',len(checks),'pose samples;',len(owned),'resources')
