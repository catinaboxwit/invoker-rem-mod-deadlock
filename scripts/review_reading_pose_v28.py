"""Verify the lifted compiled book, hand clearance and milder head angle."""
import bpy,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1];source=(ROOT/'scripts/review_skeletal_book_v27.py').read_text().replace('v27_','v28_');prefix=source.split('checks=[]')[0];exec(prefix,globals())
from v23_native import dm,channels,sample
old=json.loads((ROOT/'config/runtime_v27_plan.json').read_text());oldclip=next(r for r in old['clips'] if r['name']=='out_of_combat_stand_idle');old_channels=channels(dm.load(str(Path(old['content'])/oldclip['dmx'])));body=next(o for o in meshes if any(s.material and s.material.name=='invoker_kid_body' for s in o.material_slots));left_groups={g.index for g in body.vertex_groups if g.name=='hand_L' or g.name.startswith('finger_') and g.name.endswith('_L')};hand_indices=[v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in left_groups)>.7];assert len(hand_indices)>20
def hand_points():
 ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();p=np.array([list(ev.matrix_world@m.vertices[i].co) for i in hand_indices]);ev.to_mesh_clear();return p
rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle'];reading=[]
for frame in range(39):
 scene.frame_set(frame);apply();points3=geometry();center=points3.mean(0);basis=np.linalg.svd(points3-center,full_matrices=False)[2];normal=basis[-1]
 if normal[2]<0:normal=-normal
 hp=hand_points();uv=(hp-center)@basis[:2].T;pageuv=(points3-center)@basis[:2].T;inside=np.all((uv>=pageuv.min(0)-.005)&(uv<=pageuv.max(0)+.005),axis=1);assert inside.any();gap=float(np.median((points3-center)@normal)-np.max((hp[inside]-center)@normal));h=native_pose('head');f=h.to_quaternion()@Vector((0,1,0));pitch=math.degrees(math.atan2(-f.z,math.hypot(f.x,f.y)));assert pitch<=20.5;v=sample(old_channels[('head','orientation')],frame/30);oldrot=native_pose('neck_0').to_quaternion()@Quaternion((v[3],*v[:3]));of=oldrot@Vector((0,1,0));oldpitch=math.degrees(math.atan2(-of.z,math.hypot(of.x,of.y)));reading.append({'frame':frame,'hand_below_page_center_plane_m':gap,'head_downward_pitch_degrees':pitch,'test27_head_downward_pitch_degrees':oldpitch,'book_center_world_m':center.tolist()})
reading_details={'hand_vertices_checked':len(hand_indices),'samples':reading,'minimum_hand_below_page_center_plane_m':min(r['hand_below_page_center_plane_m'] for r in reading),'maximum_head_downward_pitch_degrees':max(r['head_downward_pitch_degrees'] for r in reading)};assert reading_details['minimum_hand_below_page_center_plane_m']>.005,reading_details
suffix='checks=[]'+source.split('checks=[]',1)[1];suffix=suffix.replace("'book_render_controls':len(names),","'book_render_controls':len(names),'reading_pose':reading_details,");suffix=suffix.replace("('weapon_to_occ_idle',24,'opening')","('out_of_combat_stand_idle',19,'side')");suffix=suffix.replace("cam.location=focus+Vector((2.6,-4.2,2.3))","cam.location=focus+Vector((3,-1,1.2) if label=='side' else (2.6,-4.2,2.3))").replace('cam.data.ortho_scale=2.2','cam.data.ortho_scale=1.3 if label==\'side\' else 2.2');exec(suffix,globals())
