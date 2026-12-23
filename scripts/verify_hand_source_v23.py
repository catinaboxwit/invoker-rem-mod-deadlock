"""Compare the compiled constrained hand surface against the actual Persona idle mesh."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_claw_movement_v23.py').read_text().split('body=next')[0],globals())
hero=rig;hero.animation_data.action,hero.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);bpy.context.view_layer.update();constrain();claw();hand=native_pose('hand_R');targetbody=next(o for o in meshes if any(s.material and s.material.name=='invoker_kid_body' for s in o.material_slots));graph=bpy.context.evaluated_depsgraph_get();ev=targetbody.evaluated_get(graph);em=ev.to_mesh();target=[]
for v in targetbody.data.vertices:
 owners=[targetbody.vertex_groups[a.group].name for a in v.groups if a.weight>1e-6]
 if owners and all(n=='hand_R' or n.startswith('iv_hand23_') for n in owners):target.append(hand.inverted()@(ev.matrix_world@em.vertices[v.index].co))
ev.to_mesh_clear()
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/invoker_persona/idle_reference/invoker_idle.gltf'));objects=set(bpy.data.objects)-before;source=next(o for o in objects if o.type=='ARMATURE');body=max((o for o in objects if o.type=='MESH' and not o.name.startswith('Icosphere')),key=lambda o:len(o.data.vertices));binding=next((s.action,s.action_slot) for t in source.animation_data.nla_tracks for s in t.strips if s.action.name.startswith('idle_anim'));source.animation_data_clear();source.animation_data_create();source.animation_data.action,source.animation_data.action_slot=binding;scene.frame_set(0);bpy.context.view_layer.update();palm=source.matrix_world@source.pose.bones['hand_R'].matrix;ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());em=ev.to_mesh();expected=[]
for v in body.data.vertices:
 owners=[body.vertex_groups[a.group].name for a in v.groups if a.weight>1e-6]
 if owners and all(n=='hand_R' or n.startswith('finger_') and n.endswith('_R') for n in owners):expected.append((palm.inverted()@(ev.matrix_world@em.vertices[v.index].co))*.44)
ev.to_mesh_clear();tree=KDTree(len(expected))
for i,p in enumerate(expected):tree.insert(p,i)
tree.balance();errors=[tree.find(p)[2] for p in target];maximum=max(errors);assert maximum<2e-5,maximum
reverse=KDTree(len(target))
for i,p in enumerate(target):reverse.insert(p,i)
reverse.balance();back=max(reverse.find(p)[2] for p in expected);assert back<2e-5,back
report={'passed':True,'source':'Actual original Persona idle_anim frame 0, evaluated hand surface.','compiled_vertices_compared':len(target),'source_vertices_compared':len(expected),'uniform_scale':.44,'maximum_surface_distance_m':maximum,'maximum_reverse_surface_distance_m':back,'five_original_fingers_and_proportions_preserved':True,'compiled_parent_constraints_reconstructed':True,'native_game_graph_executed':False}
(ROOT/'reports/v23_hand_source_match.json').write_text(json.dumps(report,indent=2));print('COMPILED HAND MATCHES PERSONA IDLE',report,flush=True)
