import hashlib,json,numpy as np
from pathlib import Path
from runtime_common import ROOT
from v23_native import dm
from cloth_pose46 import Gltf
from surface_match47 import match
from kv3_resource_writer import blocks
p=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v56_plan.json').read_text());cfg=json.loads((ROOT/'config/v57_rear_shirt.json').read_text());allowed=set(cfg['rear_source_positions']);ds={v:dm.load(str(Path(plan['content'])/plan['hero_dmx'])) for v,plan in [(56,old),(57,p)]};ms={v:{e.name:e for e in d.elements if e.type=='DmeMesh'} for v,d in ds.items()}
for name,m in ms[57].items():
 a=ms[56][name]['currentState'];b=m['currentState']
 for key in a.keys():
  aa,bb=np.array(a[key]),np.array(b[key])
  if name=='Invoker_Body' and key in ('position$0','blendweights$0','blendindices$0'):
   dim=3 if key=='position$0' else 4;changed=set(np.flatnonzero(np.any(aa.reshape(-1,dim)!=bb.reshape(-1,dim),axis=1)));assert changed<=allowed,(name,key)
  elif name=='Invoker_Body' and key=='normal$0':
   pi=np.array(b['position$0Indices']);ni=np.array(b['normal$0Indices']);permitted=set(ni[np.isin(pi,list(allowed))]);assert set(np.flatnonzero(np.any(aa!=bb,axis=1)))<=permitted
  else:assert np.array_equal(aa,bb),(name,key)
 for fa,fb in zip(ms[56][name]['faceSets'],m['faceSets']):assert list(fa['faces'])==list(fb['faces'])
assert cfg['deep_waist_release_gain']==.02
regions=json.loads((ROOT/'reports/v57_belt_regions.json').read_text())['samples'];region_rows=lambda v:[{k:x for k,x in r.items() if k!='version'} for r in regions if r['version']==v];assert region_rows(56)==region_rows(57)
stage=json.loads((ROOT/'reports/v57_staging.json').read_text());assert stage['added_belt_surface_constraints']==0
assert json.loads((ROOT/'reports/v56_model.json').read_text())['m_modelSkeleton']==json.loads((ROOT/'reports/v57_model.json').read_text())['m_modelSkeleton']
ba=dm.load(str(Path(old['content'])/old['belt_dmx']));bb=dm.load(str(Path(p['content'])/p['belt_dmx']));bma={e.name:e for e in ba.elements if e.type=='DmeMesh'};bmb={e.name:e for e in bb.elements if e.type=='DmeMesh'}
for name,m in bma.items():
 for key in m['currentState'].keys():assert np.array_equal(np.array(m['currentState'][key]),np.array(bmb[name]['currentState'][key])),('belt',name,key)
g=Gltf(ROOT/'assets/compiled_review/v57_garments.gltf');before=Gltf(ROOT/'assets/compiled_review/v56_garments.gltf');body=next(q for q in g.primitives if q['material']=='invoker_kid_body');oldbody=next(q for q in before.primitives if q['material']=='invoker_kid_body');mapping=match(oldbody,body);a=before.pose(oldbody,before.worlds('weapon_stand_idle',0));b=g.pose(body,g.worlds('weapon_stand_idle',0));standerror=float(np.linalg.norm(a[oldbody['used']]-b[mapping[oldbody['used']]],axis=1).max());assert standerror<.0015,standerror
name=p['hero_model']+'_c';base=ROOT/p['base'];payload=ROOT/p['payload'];assert dict(blocks((base/name).read_bytes())[1])[b'PHYS']==dict(blocks((payload/name).read_bytes())[1])[b'PHYS'];checks=[]
for clip in g.anim:
 end=max(float(g.acc(s['input'])[-1,0]) for s in g.anim[clip]['samplers'])
 for t in (0,end*.5,end):
  w=g.worlds(clip,t)
  for q in g.primitives:assert np.isfinite(g.pose(q,w)).all()
  checks.append([clip,float(t)])
comparison=json.loads((ROOT/'reports/v57_controlled_shirt_comparison.json').read_text());s=comparison['summary'];assert s['57']<s['56'];extra=s['56']-s['46'];removed=s['56']-s['57'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};changed=sorted(n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes());report={'passed':True,'changed_rear_shirt_vertices':len(allowed),'all_other_source_mesh_data_exact56':True,'all_physics_bytes_exact56':True,'deep_waist_release_gain':cfg['deep_waist_release_gain'],'belt_mesh_exact56':True,'compiled_standing_max_difference_m':standerror,'finite_pose_checks':checks,'controlled_comparison':s,'fraction_extra_contacts_removed_vs46':removed/extra,'native_cloth_not_simulated':True,'changed_resources':changed,'payload_hashes':{n:hashlib.sha256((payload/n).read_bytes()).hexdigest() for n in changed},'unchanged_resources':len(owned)-len(changed),'native_game_tested':False};(ROOT/'reports/v57_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT57 PASS',len(allowed),'rear vertices; standing error',standerror,'extra contacts removed',removed/extra)
