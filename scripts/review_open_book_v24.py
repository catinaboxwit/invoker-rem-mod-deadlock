"""Review compiled opening morphs and actual compiled idle guide, without the game solver."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from runtime_common import parse_kv3
path=ROOT/'assets/compiled_review/v24_open_book.gltf';doc=json.loads(path.read_text());opening=json.loads((ROOT/'config/v24_book_opening.json').read_text());doc['meshes'][-1]['extras']['targetNames']=opening['morphs'];path.with_name('v24_named_open_book.gltf').write_text(json.dumps(doc))
code=(ROOT/'scripts/review_garments_neck_v21.py').read_text().split('samples=[]')[0].replace('v21_garments_neck.gltf','v24_named_open_book.gltf').replace('v21_garments_neck_review.gltf','v24_open_book_review.gltf');exec(code,globals())
data=json.loads((ROOT/'reports/v24_model.json').read_text());constraints=parse_kv3(data['m_modelInfo']['m_keyValueText'])['BoneConstraintList'];fingerref=json.loads((ROOT/'config/v23_persona_reference.json').read_text());wrist=next(c for c in constraints if c['_class']=='COrientConstraint' and c['m_slaves'][0]['m_nBoneHash']==3782808388);fingers=[c for c in constraints if c['_class']=='CParentConstraint' and c['m_targets'][0]['m_nBoneHash']==3782808388];drivers=[c for c in constraints if c.get('m_sMorphChannelName','').startswith('iv_book_open_')];assert len(fingers)==16 and len(drivers)==8
book=next(o for o in meshes if any(s.material and s.material.name=='case_straps22' for s in o.material_slots));assert len(book.data.shape_keys.key_blocks)==9
def q(v):return Quaternion((v[3],v[0],v[1],v[2]))
def set_native(name,m):
 rig.pose.bones[name].matrix=rig.matrix_world.inverted()@m@native_rest[name].inverted()@display_rest[name];bpy.context.view_layer.update()
def apply():
 constrain();hand=native_pose('hand_R');rotation=native_pose('arm_lower_R').to_quaternion()@q(wrist['m_targets'][0]['m_qOffset']);m=rotation.to_matrix().to_4x4();m.translation=hand.translation;set_native('hand_R',m);hand=native_pose('hand_R')
 for name,c in zip(fingerref['mapping'].values(),fingers):
  target=c['m_targets'][0];m=(hand.to_quaternion()@q(target['m_qOffset'])).to_matrix().to_4x4();m.translation=hand@Vector([x*.0254 for x in target['m_vOffset']]);set_native(name,m)
 guide=native_pose('tail_8');direction=(native_pose('tail_7').translation-guide.translation).normalized();rot=guide.to_quaternion();angle=math.degrees(math.acos(max(-1.,min(1.,direction.dot(rot@Vector((0,0,1)))))));fade=abs(direction.dot(rot@Vector((0,1,0))));weights=[]
 for name,driver in zip(opening['morphs'],drivers):
  a,b,c,d=driver['m_flRemap'];w=(c+(d-c)*max(0,min(1,(angle-a)/(b-a))))*(1-fade);book.data.shape_keys.key_blocks[name].value=w;weights.append(w)
 bpy.context.view_layer.update();return angle,weights
checks=[]
for name in ('weapon_stand_idle','weapon_to_occ_idle','out_of_combat_stand_idle','weapon_run_n'):
 rig.animation_data.action,rig.animation_data.action_slot=actions[name];end=round(rig.animation_data.action.frame_range[1]);rows=[]
 for f in range(end+1):
  scene.frame_set(f);angle,weights=apply();rows.append({'time':f/30,'guide_angle':angle,'weights':weights})
 if name=='weapon_to_occ_idle':
  assert max(sum(r['weights']) for r in rows if r['time']<=.5)<.002
  assert min(sum(r['weights']) for r in rows if r['time']>=1.1)>7.99
 elif name=='out_of_combat_stand_idle':assert min(sum(r['weights']) for r in rows)>7.99
 else:assert max(sum(r['weights']) for r in rows)<.002
 checks.append({'clip':name,'samples':rows})
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply();palm=Vector(json.loads((ROOT/'config/v24_upward_claw.json').read_text())['palm_normal_hand_local']);up=(native_pose('hand_R').to_quaternion()@palm).z;assert up>.999
report={'passed':True,'compiled_idle_delay_seconds':.5,'compiled_open_by_seconds':1.1,'held_open_in_resting_idle':True,'closed_in_stand_and_run':True,'idle_palm_up_alignment':up,'poses':checks,'native_game_graph_or_physics_executed':False}
(ROOT/'reports/v24_pose_review.json').write_text(json.dumps(report,indent=2));print('COMPILED CLOCK/WRIST/MORPH CHECKS PASSED',flush=True)
camera=bpy.data.objects.new('Book24Camera',bpy.data.cameras.new('Book24Camera'));scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for name,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(offset);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=850;scene.render.resolution_y=850;scene.render.resolution_percentage=100
def render(filename,focus,offset,scale):
 camera.location=focus+Vector(offset);camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale;scene.render.filepath=str(ROOT/'assets/rigged/previews'/filename);bpy.ops.render.render(write_still=True)
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply();render('v24_upward_claw.png',native_pose('hand_R').translation,(2,-4,3),.42)
for name,frame,label in [('weapon_to_occ_idle',15,'delay_050'),('weapon_to_occ_idle',24,'opening_080'),('weapon_to_occ_idle',33,'open_110'),('out_of_combat_stand_idle',0,'held_open')]:
 rig.animation_data.action,rig.animation_data.action_slot=actions[name];scene.frame_set(frame);apply();render('v24_book_'+label+'.png',Vector((0,0,.9)),(2.6,-4.2,2.8),2.3)
print('RENDERED COMPILED BOOK/CLAW REVIEW; native cloth and graph unexecuted.',flush=True)
