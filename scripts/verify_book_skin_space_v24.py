"""Verify native-source coordinates against the compiled book's actual skinning."""
import bpy,json,math,struct,sys
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_open_book_v24.py').read_text().split('checks=[]')[0],globals())
from v23_native import dm
rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle'];scene.frame_set(0);apply();graph=bpy.context.evaluated_depsgraph_get();ev=book.evaluated_get(graph);mesh=ev.to_mesh()
def centroid(triangles):
 p=np.array(triangles);area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2;return (p.mean(1)*area[:,None]).sum(0)/area.sum()
actual=[]
for p in mesh.polygons:
 if book.material_slots[p.material_index].material.name!='invoker_kid_book':continue
 for i in range(1,len(p.vertices)-1):actual.append([list(ev.matrix_world@mesh.vertices[j].co) for j in (p.vertices[0],p.vertices[i],p.vertices[i+1])])
actual=centroid(actual);ev.to_mesh_clear();gltf=json.loads((ROOT/'assets/compiled_review/v24_open_book.gltf').read_text());sk=gltf['skins'][-1];index=next(i for i,n in enumerate(sk['joints']) if gltf['nodes'][n]['name']=='pillow_1');a=gltf['accessors'][sk['inverseBindMatrices']];view=gltf['bufferViews'][a['bufferView']];blob=(ROOT/'assets/compiled_review'/gltf['buffers'][view['buffer']]['uri']).read_bytes();offset=view.get('byteOffset',0)+a.get('byteOffset',0)+index*64;raw=struct.unpack_from('<16f',blob,offset);ibm=Matrix([raw[i:i+4] for i in range(0,16,4)]).transposed();axis=Matrix.Rotation(math.pi/2,4,'X');D=native_pose('pillow_1')@ibm@axis.inverted()@Matrix.Rotation(-math.pi/2,4,'Z')
plan=json.loads((ROOT/'config/runtime_v24_plan.json').read_text());source=dm.load(str(Path(plan['content'])/plan['native_case_dmx']));sm=next(e for e in source.elements if e.type=='DmeMesh');p=np.load(ROOT/'reports/v24_book_authored_poses.npz')['positions'][-1];native=[];t=[]
for i in sm['faceSets'][0]['faces']:
 if i==-1:native.append([list(D@Vector(p[j]*.0254)) for j in t]);t=[]
 else:t.append(i)
expected=centroid(native);error=float(np.linalg.norm(expected-actual));assert error<.001,error
target=np.array(json.loads((ROOT/'config/v24_reading_fit.json').read_text())['desired_open_center_world_m']);placement=float(np.linalg.norm(actual-target));assert placement<.06,placement
report={'passed':True,'compiled_vs_native_skin_surface_centroid_error_m':error,'reading_center_error_m':placement,'compiled_open_center_world_m':actual.tolist(),'actual_mesh_inverse_bind_and_source_forward_axis_used':True,'full_game_graph_executed':False};(ROOT/'reports/v24_book_skin_verification.json').write_text(json.dumps(report,indent=2));print('BOOK SKIN SPACE VERIFIED',report,flush=True)
