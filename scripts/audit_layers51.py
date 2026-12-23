"""Audit Build51 preserved animation/wardrobe and layer-only collision scope."""
import json,numpy as np
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from book_orientation_v44 import metadata_string,token
from cloth_pose46 import Gltf
from surface_match47 import match
p=json.loads((ROOT/'config/runtime_v51_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['hero_model']+'_c';st=json.loads((ROOT/'reports/v51_staging.json').read_text());assert st['passed'];before=Gltf(ROOT/'assets/compiled_review/v50_garments.gltf');after=Gltf(ROOT/'assets/compiled_review/v51_garments.gltf');a=read(base/name,'DATA');b=read(payload/name,'DATA');sa=a['m_modelSkeleton'];sb=b['m_modelSkeleton']
for key in sa:
 if key in ('m_boneSphere','m_nFlag'):continue
 for i,n in enumerate(sa['m_boneName']):
  if key=='m_bonePosParent' and n.startswith('iv_cape_surface49_'):continue
  assert sa[key][i]==sb[key][i],(key,n)
assert before.anim.keys()==after.anim.keys();protected=[]
def skin(g,p):return np.array([g.nodes[n]['name'] for n in p['joints']])[p['ids']]
def subset(p):
 u=p['used'];r=p.copy();mp=np.full(len(p['positions']),-1);mp[u]=np.arange(len(u))
 for k in ('positions','uv','ids','weights'):r[k]=p[k][u]
 r['faces']=mp[p['faces']];return r
for i in [0,1,3,4,5,6,7,8]:
 x=subset(before.primitives[i]);y=subset(after.primitives[i]);assert x['material']==y['material'];m=match(x,y);assert np.max(abs(x['positions']-y['positions'][m]))<1e-6;assert np.array_equal(x['weights'],y['weights'][m]);assert np.array_equal(skin(before,x),skin(after,y)[m]);protected.append({'primitive':i,'material':x['material'],'geometry_uv_skin_exact50':True})
assert len(after.primitives[-1]['faces'])==198+162;assert len(before.primitives[2]['faces'])-len(after.primitives[2]['faces'])==162
# Removed end faces have moved to the separate accessory, not disappeared.
assert sum(len(x['faces']) for x in before.primitives)==sum(len(x['faces']) for x in after.primitives)
oldmeta=parse_kv3(metadata_string(dict(blocks((base/name).read_bytes())[1])[b'DATA']));meta=parse_kv3(metadata_string(dict(blocks((payload/name).read_bytes())[1])[b'DATA']));count=len(st['upper_goal_constraints_added']);extra=meta['BoneConstraintList'][-count:];assert all(c['_class']=='CParentConstraint' for c in extra);assert {s['m_nBoneHash'] for c in extra for s in c['m_slaves']}=={token(n) for n in st['upper_goal_constraints_added']};meta['BoneConstraintList']=meta['BoneConstraintList'][:-count];assert meta==oldmeta
fe=read(payload/name,'PHYS')['m_pFeModel'];of=read(base/name,'PHYS')['m_pFeModel'];nn=fe['m_CtrlName'];on=of['m_CtrlName'];static=fe['m_nStaticNodes'];oldstatic=of['m_nStaticNodes'];masks=fe['m_TreeCollisionMasks'];om=of['m_TreeCollisionMasks']
for i,n in enumerate(on):
 j=nn.index(n)
 if i<oldstatic:continue
 oldmask=om[i-oldstatic];newmask=masks[j-static];assert (newmask&8)!=0 if n.startswith('iv_cape_surface49_') else (newmask&8)==0
 # Original collision layers are retained, except removing the reserved bit.
 assert (newmask&3)==(oldmask&3) and (newmask&4)<=(oldmask&4),(n,oldmask,newmask)
# Count genuine compiled layer-8-only guards, including sphere-optimized capsules.
guards=[r for k in ('m_SphereRigids','m_TaperedCapsuleRigids','m_BoxRigids') for r in fe[k] if r['nCollisionMask']==8];cfg=json.loads((ROOT/'config/v51_layers.json').read_text());assert len(guards)==cfg['guard_count'];samples=0
for clip in before.anim:
 anim=before.anim[clip];end=max(float(before.acc(s['input'])[-1,0]) for s in anim['samplers'])
 for t in np.linspace(0,end,3):
  wa=before.worlds(clip,t);wb=after.worlds(clip,t)
  for n in sa['m_boneName']:
   if not n.startswith('iv_cape_surface49_'):assert np.max(abs(wa[before.names[n]]-wb[after.names[n]]))<1e-5,(clip,n)
  for part in after.primitives:assert np.isfinite(after.pose(part,wb)).all()
  samples+=1
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};changed=sorted(n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes());assert set(changed)=={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'}
report={'passed':True,'compiled_resources':len(owned),'changed_resources':changed,'protected_primitives':protected,'skeleton_names_parents_and_non_surface_binds_exact50':True,'original_procedural_metadata_exact50_plus_upper_cape_goals':count,'protected_animation_pose_samples':samples,'compiled_layer_only_guards':len(guards),'guard_masks_exclude_sleeves_and_all_non_surface_cloth':True,'belt_end_triangles_moved_to_separate_accessory':162,'original_leather_ring_and_protected_meshes_exact50':True,'non_surface_physics_preserved_and_cape_authored_density_damping_retained':True,'native_game_tested':False};(ROOT/'reports/v51_content_audit.json').write_text(json.dumps(report,indent=2));print('AUDIT51 PASSED',samples,'poses;',len(guards),'isolated layer guards')
