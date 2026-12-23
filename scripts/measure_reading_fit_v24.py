"""Fit the open book above the held palm, with its pages directed toward the face."""
import bpy,json,math,struct
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
exec((ROOT/'scripts/review_open_book_v24.py').read_text().split('checks=[]')[0],globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['out_of_combat_stand_idle'];scene.frame_set(0);apply();graph=bpy.context.evaluated_depsgraph_get();ev=book.evaluated_get(graph);mesh=ev.to_mesh();used={v for p in mesh.polygons if book.material_slots[p.material_index].material.name=='invoker_kid_book' for v in p.vertices};center=sum((ev.matrix_world@mesh.vertices[i].co for i in used),Vector())/len(used);ev.to_mesh_clear()
hand=native_pose('hand_L').translation;head=native_pose('head').translation;wanted_center=hand+Vector((0,-.16,.04));normal=((head-wanted_center).normalized()*.5+Vector((0,0,.65))).normalized();spine=Vector((0,0,1))-normal*normal.z;spine.normalize();spread=normal.cross(spine).normalized();desired=Matrix(((spread.x,normal.x,spine.x),(spread.y,normal.y,spine.y),(spread.z,normal.z,spine.z)))
F=Matrix(opening['source_to_native_matrix']);sourceRotation=F.to_quaternion().to_matrix()
# The suitcase mesh has its own inverse bind matrices and FBX forward axis;
# using the character's render bind is incorrect for this native source.
gltf=json.loads((ROOT/'assets/compiled_review/v24_open_book.gltf').read_text());sk=gltf['skins'][-1];index=next(i for i,n in enumerate(sk['joints']) if gltf['nodes'][n]['name']=='pillow_1');a=gltf['accessors'][sk['inverseBindMatrices']];view=gltf['bufferViews'][a['bufferView']];blob=(ROOT/'assets/compiled_review'/gltf['buffers'][view['buffer']]['uri']).read_bytes();offset=view.get('byteOffset',0)+a.get('byteOffset',0)+index*64;raw=struct.unpack_from('<16f',blob,offset);ibm=Matrix([raw[i:i+4] for i in range(0,16,4)]).transposed();axis=Matrix.Rotation(math.pi/2,4,'X');ibm=ibm@axis.inverted();sourceAxis=Matrix.Rotation(-math.pi/2,4,'Z');D=native_pose('pillow_1')@ibm@sourceAxis
oldfile=ROOT/'config/v24_reading_fit.json'
if oldfile.exists():
 oldH=Matrix(json.loads(oldfile.read_text())['native_rest_correction']);oldH.translation*=.0254;center=D@oldH.inverted()@D.inverted()@center
worldRotation=D.to_quaternion().to_matrix()@sourceRotation;rotation=desired@worldRotation.inverted();Hworld=Matrix.Translation(wanted_center)@(rotation.to_4x4()@Matrix.Scale(.75,4))@Matrix.Translation(-center);Hrest=D.inverted()@Hworld@D;Hrest.translation*=39.37007874015748
report={'native_rest_correction':[list(r) for r in Hrest],'reading_reference_clip':'out_of_combat_stand_idle frame 0','closed_carry_unchanged':True,'page_normal_toward_head':list(normal),'original_open_center_world_m':list(center),'desired_open_center_world_m':list(wanted_center),'reading_scale':.75,'actor_and_arm_animation_unchanged':True}
(ROOT/'config/v24_reading_fit.json').write_text(json.dumps(report,indent=2));print('READING FIT',report,flush=True)
