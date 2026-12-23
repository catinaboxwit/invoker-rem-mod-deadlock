"""Measure a small neck reduction and Persona-sized, equal overhead orbs."""
import bpy,json
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0].replace('v27_','v34_'),globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply();neck=native_pose('neck_0');head=native_pose('head');vertical=head.translation.z-neck.translation.z;shift=vertical*.06
p=json.loads((ROOT/'config/runtime_v36_plan.json').read_text());md=parse_kv3((Path(p['content'])/p['hero_model']).read_text());cs=next(n for n in md['rootNode']['children'] if n['_class']=='AnimConstraintList')['children'];rule=next(c for c in cs if c.get('name')=='persona_head_extension_damping');weight=rule['children'][0]['weight'];delta=neck.to_quaternion().inverted()@Vector((0,0,-shift/weight/.0254));target=Vector(rule['children'][1]['relative_origin'])+delta
orbs=json.loads((ROOT/'config/v22_animated_orbs.json').read_text());radii={r['name']:r['bounding_radius_m_all_frames']/r['scale']*.44 for r in orbs};radius=float(np.mean(list(radii.values())))
rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle'];scene.frame_set(0);apply();points3=[]
for obj in meshes:
 if any(s.material and s.material.name=='case_straps22' for s in obj.material_slots):continue
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();points3.extend(ev.matrix_world@v.co for v in m.vertices);ev.to_mesh_clear()
h=native_pose('head');spine=native_pose('spine_3');height=max(v.z for v in points3)-shift;center=Vector((h.translation.x,h.translation.y,height+radius+.075));offset=spine.inverted()@center
out={'additional_neck_vertical_reduction_fraction':.06,'old_idle_neck_vertical_m':vertical,'additional_idle_head_lowering_m':shift,'head_constraint_target_source':list(target),'persona_reference_model_scale':.44,'persona_original_orb_radii_m':radii,'equal_reading_orb_radius_m':radius,'reading_orbit_radius_m':max(.32,2*radius/3**.5+.045),'overhead_center_spine3_local_source':list(offset/.0254),'overhead_center_idle_world_m':list(center),'head_clearance_below_orbs_m':.075,'closed_orbit_radius_m':.0624,'state_smoothing_per_step':.12,'native_animation_clips_unchanged':True}
(ROOT/'config/v36_reading_reference.json').write_text(json.dumps(out,indent=2));print('READING MEASUREMENTS',out,flush=True)
