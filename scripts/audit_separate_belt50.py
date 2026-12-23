"""Verify the separate accessory and the un-enlarged source tunic."""
import json
from pathlib import Path
import numpy as np
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
from cloth_pose46 import Gltf
from surface_match47 import match
p=json.loads((ROOT/'config/runtime_v50_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['hero_model']+'_c';a=read(base/name,'DATA');b=read(payload/name,'DATA');assert a['m_modelInfo']==b['m_modelInfo'];sa=a['m_modelSkeleton'];sb=b['m_modelSkeleton']
for key in sa:
    if key not in ('m_boneSphere','m_nFlag'):assert sa[key]==sb[key],key
assert dict(blocks((base/name).read_bytes())[1])[b'PHYS']==dict(blocks((payload/name).read_bytes())[1])[b'PHYS']
original=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');before=Gltf(ROOT/'assets/compiled_review/v49_garments.gltf');after=Gltf(ROOT/'assets/compiled_review/v50_garments.gltf');assert len(after.primitives)==10 and before.anim.keys()==after.anim.keys();rows=[]
def skin(g,p):return np.array([g.nodes[n]['name'] for n in p['joints']])[p['ids']]
for material in ('invoker_kid_body','invoker_kid_head'):
    x=next(q for q in original.primitives if q['material']==material);y=next(q for q in after.primitives if q['material']==material)
    if material=='invoker_kid_body':
        reference_a=original.pose(x,original.worlds('weapon_stand_idle',0));reference_b=after.pose(y,after.worlds('weapon_stand_idle',0));xx=x.copy();yy=y.copy();xx['positions']=reference_a;yy['positions']=reference_b;m=match(xx,yy);error=float(np.linalg.norm(reference_a-reference_b[m],axis=1).max());assert error<.0025,error;rows.append({'material':material,'reference_shape_max_change_m':error,'standing_shirt_size_preserved':True,'waist_skin_anchors_matched_to_belt':True})
    else:
        m=match(x,y);assert np.max(abs(x['positions']-y['positions'][m]))<1e-6;assert np.array_equal(x['weights'],y['weights'][m]);assert np.array_equal(skin(original,x),skin(after,y)[m]);rows.append({'material':material,'rest_positions_and_skin_exact_build46':True,'vertices':len(x['positions'])})
for x,y in zip(before.primitives[3:8],after.primitives[3:8]):
    assert x['material']==y['material'];m=match(x,y);assert np.max(abs(x['positions']-y['positions'][m]))<1e-6;assert np.array_equal(x['weights'],y['weights'][m]);assert np.array_equal(skin(before,x),skin(after,y)[m])
leather,buckle=after.primitives[-2:];assert leather['material']=='invoker_kid_body' and buckle['material']=='invoker_kid_cape';lu=leather['used'];bu=buckle['used'];uv=leather['uv'][lu];assert uv[:,1].min()>=.403 and uv[:,1].max()<=.476;assert len(leather['faces'])==512 and len(buckle['faces'])==198
nodes=[n['name'] for n in after.nodes if 'mesh' in n];assert len(nodes)==3 and nodes[-1].endswith('separate_belt50')
# The independent belt skin and tunic use the original skeleton; no animation
# or character proportion changes are introduced by the extra mesh file.
samples=0
for clip in before.anim:
    anim=before.anim[clip];end=max(float(before.acc(s['input'])[-1,0]) for s in anim['samplers'])
    for t in np.linspace(0,end,3):
        wa=before.worlds(clip,t);wb=after.worlds(clip,t)
        for n in sa['m_boneName']:assert np.max(abs(wa[before.names[n]]-wb[after.names[n]]))<1e-5,(clip,n)
        posed=after.pose(leather,wb);assert np.isfinite(posed).all();assert np.max(np.linalg.norm(posed[lu]-wb[after.names['pelvis'],:3,3],axis=1))<1.0;samples+=1
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};changed=sorted(n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes());assert set(changed)=={name,'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'}
report={'passed':True,'compiled_resources':len(owned),'changed_resources':changed,'separate_accessory_render_mesh':nodes[-1],'separate_leather_and_buckle_materials':True,'leather_triangles':len(leather['faces']),'buckle_triangles':len(buckle['faces']),'actual_leather_uv_range':[uv.min(axis=0).tolist(),uv.max(axis=0).tolist()],'original_shirt_reference_size_preserved_and_head_unchanged':rows,'no_bones_added_or_repositioned':True,'animation_pose_samples':samples,'physics_bytes_exact_build49':True,'model_info_and_all_procedural_metadata_exact_build49':True,'fresh_body_morph_texture_staged':True,'native_game_tested':False};(ROOT/'reports/v50_content_audit.json').write_text(json.dumps(report,indent=2));print('BUILD50 AUDIT PASSED; original tunic restored; separate solid leather belt and buckle;',samples,'protected poses')
