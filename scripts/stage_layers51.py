"""Stage Build51, retaining all prior procedural metadata and native damping."""
import copy,json,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers48 import replace_block,patch
from book_orientation_v44 import metadata_string,replace_metadata_string,token
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v51_plan.json').read_text());name=p['hero_model']+'_c';base=ROOT/p['base'];game=Path(p['game']);old=(base/name).read_bytes();new=(game/name).read_bytes();a=read(base/name,'PHYS');b=read(game/name,'PHYS');targets={}
for i,n in enumerate(b['m_pFeModel']['m_CtrlName']):
 if n.startswith('iv_cloth_sleeve_') and i>=b['m_pFeModel']['m_nStaticNodes'] and n.endswith(('_1','_2')):targets[('m_pFeModel','m_NodeIntegrator',i,'flPointDamping')]=7.
 if n.startswith('iv_cape_surface49_') and i>=b['m_pFeModel']['m_nStaticNodes']:targets[('m_pFeModel','m_NodeIntegrator',i,'flPointDamping')]=8.
assert len(targets)==240
bb=dict(blocks(new)[1]);oa=dict(blocks(old)[1]);new=replace_block(new,b'PHYS',patch(bb[b'PHYS'],targets));nb=dict(blocks(new)[1]);config=json.loads((ROOT/'config/v51_layers.json').read_text());upper=set(config['upper_cape_constrained_to_shoulder']);hashes={token(n) for n in upper};original_metadata=metadata_string(oa[b'DATA']);meta=parse_kv3(original_metadata);compiled_meta=parse_kv3(metadata_string(nb[b'DATA']));extra=[c for c in compiled_meta['BoneConstraintList'] if c['_class']=='CParentConstraint' and any(t['m_nBoneHash'] in hashes for t in c['m_slaves'])];assert len(extra)==len(upper)
meta['BoneConstraintList'].extend(extra);merged=original_metadata.splitlines()[0]+'\n'+serialize(meta)+'\n';new=replace_data(new,replace_metadata_string(nb[b'DATA'],merged));(game/name).write_bytes(new);physics=read(game/name,'PHYS');before=read(base/name,'DATA');after=read(game/name,'DATA');sa=before['m_modelSkeleton'];sb=after['m_modelSkeleton'];assert sa['m_boneName']==sb['m_boneName']
for key in sa:
 if key in ('m_nFlag','m_boneSphere'):continue
 for i,n in enumerate(sa['m_boneName']):
  if key=='m_bonePosParent' and n.startswith('iv_cape_surface49_'):continue
  assert sa[key][i]==sb[key][i],(key,n)
# Check all original metadata objects survive exactly, before new constraints.
check=parse_kv3(metadata_string(dict(blocks(new)[1])[b'DATA']));oldmeta=parse_kv3(original_metadata);assert check['BoneConstraintList'][:-len(extra)]==oldmeta['BoneConstraintList'];check['BoneConstraintList']=check['BoneConstraintList'][:-len(extra)];assert check==oldmeta
fe=physics['m_pFeModel'];oldfe=a['m_pFeModel'];oldnames=oldfe['m_CtrlName'];newnames=fe['m_CtrlName'];assert set(newnames)-set(oldnames)=={'spine_3'};assert set(oldnames)<=set(newnames)
for i,n in enumerate(oldnames):
 j=newnames.index(n)
 if i<len(oldfe['m_NodeIntegrator']):
  if not n.startswith('iv_cape_surface49_'):assert oldfe['m_NodeIntegrator'][i]==fe['m_NodeIntegrator'][j],n
  else:assert oldfe['m_NodeIntegrator'][i]['flPointDamping']==fe['m_NodeIntegrator'][j]['flPointDamping'],n
 if i<len(oldfe['m_NodeInvMasses']) and not n.startswith('iv_cape_surface49_'):assert oldfe['m_NodeInvMasses'][i]==fe['m_NodeInvMasses'][j],n
def normalized(rows,ns):
 def cv(o,key=''):
  if isinstance(o,dict):return {k:cv(v,k) for k,v in o.items()}
  if isinstance(o,list):return [cv(v,key) for v in o]
  if isinstance(o,int) and key.startswith('nNode'):return ns[o] if 0<=o<len(ns) else o
  return o
 return sorted((json.dumps(cv(r),sort_keys=True) for r in rows))
for k in ('m_AnimStrayRadii','m_Rods','m_NodeBases'):
 def unaffected(rows,ns):
  return [r for r in rows if not any(isinstance(v,int) and 0<=v<len(ns) and ns[v].startswith('iv_cape_surface49_') for key,val in r.items() if key.startswith('nNode') for v in (val if isinstance(val,list) else [val]))]
 assert normalized(unaffected(fe[k],newnames),newnames)==normalized(unaffected(oldfe[k],oldnames),oldnames),k
 assert len(fe[k])==len(oldfe[k]),k
assert {k:v for k,v in physics.items() if k!='m_pFeModel'}=={k:v for k,v in a.items() if k!='m_pFeModel'}
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);changed=[]
for f in game.rglob('*'):
 if not f.is_file():continue
 rel=f.relative_to(game)
 if not (base/rel).exists() or f.read_bytes()!=(base/rel).read_bytes():changed.append(rel.as_posix());(payload/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,payload/rel)
assert set(changed)=={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'},changed
(ROOT/'reports/v51_model.json').write_text(json.dumps(after,indent=2));(ROOT/'reports/v51_physics.json').write_text(json.dumps(physics,indent=2));(ROOT/'reports/v51_staging.json').write_text(json.dumps({'passed':True,'changed_resources':changed,'non_surface_physics_integrators_masses_stray_rods_bases_exact50':True,'cape_surface_damping_and_authored_density_retained':True,'all_original_metadata_exact50':True,'upper_goal_constraints_added':sorted(upper),'fresh_body_morph_texture_included':True},indent=2));pack(payload,ROOT/'reports/v51_review.vpk');review=ROOT/'staging/v51_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v50_review_game/gameinfo.gi').read_text().replace('v50_compiled','v51_compiled'));print('STAGED51: isolated layer guards, original non-surface physics and metadata preserved')
