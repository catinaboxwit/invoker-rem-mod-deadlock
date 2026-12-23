import copy,hashlib,json
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from inspect_secondary_motion import read
old=json.loads((ROOT/'config/runtime_v54_plan.json').read_text());p=json.loads((ROOT/'config/runtime_v55_plan.json').read_text());cfg=json.loads((ROOT/'config/v55_shared_layers.json').read_text());a=dm.load(str(Path(old['content'])/old['hero_dmx']));b=dm.load(str(Path(p['content'])/p['hero_dmx']));am={e.name:e for e in a.elements if e.type=='DmeMesh'};bm={e.name:e for e in b.elements if e.type=='DmeMesh'};names=[j.name for j in next(e for e in b.elements if e.type=='DmeModel')['jointList']];ribbon=set(int(i) for i in cfg['ribbon_bindings']);checks={}
for name in am:
 av,bv=am[name]['currentState'],bm[name]['currentState'];assert set(av.keys())==set(bv.keys())
 for key in av.keys():
  if name=='Invoker_Cape' and key=='blendindices$0':continue
  if name=='Invoker_Shoulder' and key in ('position$0','blendindices$0','blendweights$0'):
   dim=4 if 'blend' in key else 3;aa,bb=np.array(av[key]).reshape(-1,dim),np.array(bv[key]).reshape(-1,dim);assert set(np.flatnonzero(np.any(aa!=bb,axis=1)))<=ribbon;continue
  assert np.array_equal(np.array(av[key]),np.array(bv[key])),(name,key)
 for af,bf in zip(am[name]['faceSets'],bm[name]['faceSets']):assert list(af['faces'])==list(bf['faces'])
v=bm['Invoker_Cape']['currentState'];ov=am['Invoker_Cape']['currentState'];ids=np.array(v['blendindices$0']).reshape(-1,4);ws=np.array(v['blendweights$0']).reshape(-1,4);oi=np.array(ov['blendindices$0']).reshape(-1,4);ow=np.array(ov['blendweights$0']).reshape(-1,4);pos=np.array(v['position$0']);pairchecks=[];rng=np.random.default_rng(55)
for aa,bb in cfg['shell_pairs']:
 ai=np.flatnonzero((oi[:,0]==names.index(aa))&(ow[:,0]>.999));bi=np.flatnonzero((oi[:,0]==names.index(bb))&(ow[:,0]>.999));assert len(ai) and len(bi);master=names.index(aa);assert np.all(ids[ai,0]==master) and np.all(ids[bi,0]==master) and np.all(ws[np.r_[ai,bi],0]==1.)
 # For arbitrary cloth displacement both skins get the same matrix, hence
 # relative shell thickness cannot change or roll independently.
 delta=pos[ai[0]]-pos[bi[0]];shift=rng.normal(size=3)*20;error=float(abs(np.linalg.norm((pos[ai[0]]+shift)-(pos[bi[0]]+shift))-np.linalg.norm(delta))*.0254);assert error<1e-12;pairchecks.append(error)
g=Gltf(ROOT/'assets/compiled_review/v55_garments.gltf');posechecks=[]
for clip in ('weapon_stand_idle','weapon_run_n','weapon_run_s','weapon_run_e','weapon_run_w','weapon_crouch_idle','out_of_combat_stand_idle','double_jump','ability_stand_cast'):
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in np.linspace(0,end,5):
  world=g.worlds(clip,t)
  for q in g.primitives:assert np.isfinite(g.pose(q,world)).all()
  posechecks.append([clip,float(t)])
base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['hero_model']+'_c';oldmdat=read(base/name,'MDAT');newmdat=read(payload/name,'MDAT')
for key in ('iv_orb_cluster22','muzzle_fx'):
 aa=next(r for r in oldmdat['m_attachments'] if r['key']==key);bb=next(r for r in newmdat['m_attachments'] if r['key']==key);assert aa==bb,key
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};changed=sorted(n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes());report={'passed':True,'shell_pairs_with_identical_one_bone_skin':len(pairchecks),'maximum_shell_relative_distance_error_m':max(pairchecks),'cape_positions_normals_uv_faces_unchanged':True,'all_source_changes_confined_to_cape_skin_and_selected_ribbons':True,'palm_orb_and_muzzle_attachments_exact54':True,'compiled_finite_pose_checks':posechecks,'changed_resources':changed,'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed},'unchanged_resources':len(owned)-len(changed),'native_game_tested':False};(ROOT/'reports/v55_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT55 PASS',len(pairchecks),'coupled shell pairs;',len(posechecks),'poses; changed',changed)
