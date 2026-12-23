"""Isolate ribbon collisions and preserve exact Build52 procedural metadata."""
import copy,json,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from patch_kv5_numbers53 import patch,replace_block
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v53_plan.json').read_text());base=ROOT/p['base'];game=Path(p['game']);name=p['hero_model']+'_c';old=(base/name).read_bytes();new=(game/name).read_bytes();before=read(base/name,'PHYS');physics=read(game/name,'PHYS');fe=physics['m_pFeModel'];ctrl=fe['m_CtrlName'];static=fe['m_nStaticNodes'];targets={};bowids=[]
def put(path,value):targets[('m_pFeModel',)+path]=value
for i,n in enumerate(ctrl):
 if n.startswith('iv_cloth_sleeve_') and i>=static and n.endswith(('_1','_2')):put(('m_NodeIntegrator',i,'flPointDamping'),7.)
 if n.startswith('iv_cape_surface49_') and i>=static:put(('m_NodeIntegrator',i,'flPointDamping'),8.)
 if 'iv_cloth_dota_bow_rear_' in n and i>=static:
  put(('m_NodeIntegrator',i,'flPointDamping'),7.);bowids.append(i)
masks=fe['m_TreeCollisionMasks'].copy()
for i in bowids:masks[i-static]|=16
leaves=fe['m_nNodeCount']-static
def tree_mask(i):
 if i<leaves:return masks[i]
 children=fe['m_TreeChildren'][i-leaves]['nChild'];masks[i]=tree_mask(children[0])|tree_mask(children[1]);return masks[i]
for i in range(leaves,len(masks)):tree_mask(i)
for i,(a,b) in enumerate(zip(fe['m_TreeCollisionMasks'],masks)):
 if a!=b:put(('m_TreeCollisionMasks',i),b)
guards=[]
for i,row in enumerate(fe['m_SphereRigids']):
 if ctrl[row['nNode']].startswith('iv_cape_surface49_') and row['nCollisionMask']==1:
  put(('m_SphereRigids',i,'nCollisionMask'),16);guards.append(i)
assert len(guards)==json.loads((ROOT/'config/v53_cape.json').read_text())['guard_count'];assert len(bowids)==10,len(bowids)
nb=dict(blocks(new)[1]);ob=dict(blocks(old)[1]);new=replace_block(new,b'PHYS',patch(nb[b'PHYS'],targets));nb=dict(blocks(new)[1]);new=replace_data(new,replace_metadata_string(nb[b'DATA'],metadata_string(ob[b'DATA'])));(game/name).write_bytes(new);after=read(game/name,'PHYS');data=read(game/name,'DATA');olddata=read(base/name,'DATA')
for key in olddata['m_modelSkeleton']:
 if key not in ('m_nFlag','m_boneSphere'):assert olddata['m_modelSkeleton'][key]==data['m_modelSkeleton'][key],key
assert metadata_string(dict(blocks(new)[1])[b'DATA'])==metadata_string(ob[b'DATA'])
af=after['m_pFeModel'];assert all(af['m_TreeCollisionMasks'][i-static]&16 for i in bowids);assert all(not (af['m_TreeCollisionMasks'][i-static]&16) for i in range(static,af['m_nNodeCount']) if i not in bowids)
assert all(isinstance(r['nCollisionMask'],int) for r in af['m_SphereRigids'])
assert all(isinstance(v,int) for v in af['m_TreeCollisionMasks'])
assert sum(r['nCollisionMask']==16 for r in af['m_SphereRigids'])==len(guards)
# Retained character cloth tuning must not be accidentally reset by compilation.
oldfe=before['m_pFeModel'];assert set(ctrl)==set(oldfe['m_CtrlName']);assert static==oldfe['m_nStaticNodes']
for i,n in enumerate(ctrl):
 if not ('iv_cloth_dota_bow_rear_' in n):assert af['m_NodeIntegrator'][i]==oldfe['m_NodeIntegrator'][oldfe['m_CtrlName'].index(n)],n
assert {k:v for k,v in after.items() if k!='m_pFeModel'}=={k:v for k,v in before.items() if k!='m_pFeModel'}
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);changed=[]
for f in game.rglob('*'):
 if f.is_file():
  rel=f.relative_to(game)
  if f.read_bytes()!=(base/rel).read_bytes():changed.append(rel.as_posix());shutil.copy2(f,payload/rel)
assert set(changed)=={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'},changed
(ROOT/'reports/v53_model.json').write_text(json.dumps(data,indent=2));(ROOT/'reports/v53_physics.json').write_text(json.dumps(after,indent=2));(ROOT/'reports/v53_staging.json').write_text(json.dumps({'passed':True,'changed_resources':changed,'ribbon_only_guards':len(guards),'ribbon_dynamic_controls':bowids,'skeleton_order_parents_binds_exact52':True,'procedural_metadata_exact52':True,'non_ribbon_integrators_exact52':True,'hard_physics_exact52':True},indent=2));pack(payload,ROOT/'reports/v53_review.vpk');review=ROOT/'staging/v53_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v52_review_game/gameinfo.gi').read_text().replace('v52_compiled','v53_compiled'));print('STAGED53',changed)
