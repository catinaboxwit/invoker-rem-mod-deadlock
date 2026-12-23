"""Compiled model/idle evaluation with reconstructed particle CP mathematics.

This does not execute the native particle system or the live animation graph.
"""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_reading_v36.py').read_text().split('materials=')[0],globals())

compiled=json.loads((ROOT/'reports/v36_compiled_fx.json').read_text());hitboxes=next(x['value']['m_HitBoxes'] for x in compiled['mesh_metadata']['m_hitboxsets'] if x['key']=='iv_orb36_fx');out=[]
for clip,frame in [('weapon_stand_idle',0),('weapon_run_n',5),('weapon_to_occ_idle',18),('weapon_to_occ_idle',26),('out_of_combat_stand_idle',0)]:
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);clock,weights,state_value=apply36();guide_positions=[list(native_pose(h['m_sBoneName'])@Vector(np.array(h['m_vMinBounds'])*.0254)) for h in hitboxes];out.append({'clip':clip,'frame':frame,'state':state_value,'guide_world_m':guide_positions})
(ROOT/'reports/v37_compiled_anchor_inputs.json').write_text(json.dumps(out,indent=2));print('ANCHOR INPUTS SAVED',len(out),flush=True)
