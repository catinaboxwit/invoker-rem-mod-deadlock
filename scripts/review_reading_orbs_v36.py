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
hero=rig;hero_actions=dict(actions);hero_meshes=list(meshes)
compiled=json.loads((ROOT/'reports/v36_compiled_fx.json').read_text());particles=compiled['particles'];fxbase='particles/invoker_rem/reading36/'
layout=particles[fxbase+'layout.vpcf'];ops=layout['m_PreEmissionOperators'];rate=next(o['m_flInterpRate'] for o in ops if o['_class']=='C_OP_RemapCPtoCP');arc=next(o['m_vInput2']['m_FloatComponentZ']['m_flOutput1']*.0254 for o in ops if o.get('m_nOutputCP')==4 and o['_class']=='C_OP_SetControlPointToVectorExpression');angular=next(o['m_flRotRate']['m_flLiteralValue'] for o in ops if o['_class']=='C_OP_SetControlPointRotation')
hitset=next(x['value'] for x in compiled['mesh_metadata']['m_hitboxsets'] if x['key']=='iv_orb36_fx');hitboxes=hitset['m_HitBoxes'];props=[];orbchecks=[]
for orb in ('quas','wex','exort'):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/f'assets/compiled_review/v36_orb_{orb}.gltf'));objects=set(bpy.data.objects)-before;arm=next(o for o in objects if o.type=='ARMATURE');mesh=next(o for o in objects if o.type=='MESH' and not o.name.startswith('Icosphere'));binding=next((s.action,s.action_slot) for t in arm.animation_data.nla_tracks for s in t.strips if s.action.name.startswith('invoker_'+orb+'_idle'));arm.animation_data_clear();arm.animation_data_create();arm.animation_data.action,arm.animation_data.action_slot=binding;start,end=map(round,binding[0].frame_range);radius=motion=0.;initial=None
 for f in range(start,end+1):
  scene.frame_set(f);ev=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());em=ev.to_mesh();arr=np.array([list(ev.matrix_world@v.co) for v in em.vertices]);ev.to_mesh_clear();radius=max(radius,float(np.linalg.norm(arr,axis=1).max()));initial=arr.copy() if initial is None else initial;motion=max(motion,float(np.linalg.norm(arr-initial,axis=1).max()))
 renderer=particles[fxbase+orb+'_model.vpcf']['m_Renderers'][0];scale=renderer['m_vecComponentScale']['m_FloatComponentX'];assert renderer['m_ActivityName']=='ACT_DOTA_IDLE' and renderer['m_bForceLoopingAnimation'];assert motion>.001
 orbchecks.append({'orb':orb,'compiled_idle_frames':end-start+1,'maximum_hand_radius_m':radius,'reading_scale':scale['m_flOutput1'],'maximum_reading_radius_m':radius*scale['m_flOutput1'],'maximum_idle_surface_motion_m':motion})
 orbit=particles[fxbase+orb+'_orbit.vpcf']['m_PreEmissionOperators'][0]['m_vecCP1Pos'];props.append({'orb':orb,'arm':arm,'mesh':mesh,'binding':binding,'start':start,'end':end,'arm_bind':arm.matrix_world.copy(),'mesh_bind':mesh.matrix_world.copy(),'objects':objects,'radius':radius,'scale':scale,'orbit':orbit})
 for obj in objects:obj.hide_render=True
rig=hero;actions=hero_actions;meshes=hero_meshes;rows=[];state_smooth=0.;time=0.
def provider(d,u):
 if d['m_nType']=='PF_TYPE_LITERAL':return d['m_flLiteralValue']
 t=float(np.clip((u-d.get('m_flInput0',0))/(d.get('m_flInput1',1)-d.get('m_flInput0',0)),0,1));return d.get('m_flOutput0',0)+(d.get('m_flOutput1',1)-d.get('m_flOutput0',0))*t
def guides():
 return [native_pose(h['m_sBoneName'])@Vector(np.array(h['m_vMinBounds'])*.0254) for h in hitboxes]
def surface_tree():
 vertices=[];polygons=[]
 for obj in meshes:
  ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());em=ev.to_mesh();offset=len(vertices);vertices.extend(ev.matrix_world@v.co for v in em.vertices);polygons.extend(tuple(offset+i for i in p.vertices) for p in em.polygons);ev.to_mesh_clear()
 return BVHTree.FromPolygons(vertices,polygons,all_triangles=True)
def positions(u,g,t):
 center=g[0].lerp(g[1],u)+Vector((0,0,arc*u*(1-u)));a=math.radians(angular)*t;rotation=Matrix.Rotation(a,3,'Z');out=[]
 for p in props:
  d=p['orbit'];offset=Vector([provider(d['m_FloatComponent'+k],u)*.0254 for k in ('X','Y','Z')]);out.append((center+rotation@offset,provider(p['scale'],u)))
 return out
def check(phase,clip,frame,target_override=None):
 global state_smooth,time
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);clock,weights,target=apply36();g=guides();raw=(g[2]-g[3]).length/(g[4]-g[3]).length;assert abs(raw-target)<1e-4
 if target_override is not None:raw=target_override
 state_smooth=state_smooth+(min(1,max(0,raw))-state_smooth)*rate;u=state_smooth;tree=surface_tree();pos=positions(u,g,time);clearance=min(tree.find_nearest(c)[3]-p['radius']*s for p,(c,s) in zip(props,pos));gap=min((a-b).length-pa['radius']*sa-pb['radius']*sb for i,(pa,(a,sa)) in enumerate(zip(props,pos)) for pb,(b,sb) in list(zip(props,pos))[i+1:]);rows.append({'phase':phase,'clip':clip,'frame':frame,'clock_z':clock,'raw_state':raw,'smoothed_state':u,'minimum_conservative_orb_surface_clearance_m':clearance,'minimum_orb_gap_m':gap,'center_positions_m':[list(c) for c,s in pos]});time+=1/30
 return pos
for f in (0,10,20):check('hand','weapon_stand_idle',f)
for f in range(40):check('enter','weapon_to_occ_idle',f)
for f in range(90):check('read','out_of_combat_stand_idle',f%39)
for f in range(90):check('exit','weapon_stand_idle',f%30,0.)
assert state_smooth<.001,state_smooth
maxread=[r['maximum_reading_radius_m'] for r in orbchecks];assert max(maxread)-min(maxread)<1e-6
min_gap=min(r['minimum_orb_gap_m'] for r in rows);assert min_gap>.01,min_gap
readrows=[r for r in rows if r['phase']=='read' and r['smoothed_state']>.999];assert readrows
# Measure the additional neck translation against the previous compiled target.
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);saved_dyn=dyn;dyn=json.loads((ROOT/'config/v21_garment_dynamics.json').read_text());apply36();before=native_pose('head').translation.copy();scene.frame_set(0);dyn=saved_dyn;apply36();after=native_pose('head').translation.copy();lowering=before.z-after.z;assert abs(lowering-ref['additional_idle_head_lowering_m'])<1e-5,lowering
report={'passed':min(r['minimum_conservative_orb_surface_clearance_m'] for r in rows)>.002,'compiled_orb_idles':orbchecks,'samples':rows,'minimum_conservative_orb_surface_clearance_m':min(r['minimum_conservative_orb_surface_clearance_m'] for r in rows),'minimum_orb_gap_m':min_gap,'additional_idle_head_lowering_m':lowering,'state_after_3_second_exit':state_smooth,'source_of_geometry_and_operators':'Actual compiled hero, orb models, original idle clips, FX guide hitboxes and particle definitions. CP/constraint mathematics reconstructed in Python.','native_particle_game_graph_and_physics_executed':False,'live_game_tested':False};(ROOT/'reports/v36_orb_pose_review.json').write_text(json.dumps(report,indent=2));print('ORB REVIEW',report['passed'],'CLEARANCE',report['minimum_conservative_orb_surface_clearance_m'],'GAP',min_gap,'NECK LOWERING',lowering,flush=True)
if '--checks-only' in sys.argv:raise SystemExit(0)
cam=bpy.data.objects.new('ReadingOrbs36',bpy.data.cameras.new('ReadingOrbs36'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';scene.world.color=(.18,.18,.18)
for label,offset,power in [('key',(2,-3,4),450),('fill',(-3,-1,2),350),('rim',(0,3,3),450)]:
 light=bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'));scene.collection.objects.link(light);light.location=Vector((0,0,.8))+Vector(offset);light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=power;light.data.size=4
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=1000;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
for label,clip,frame,u,t in [('hand','weapon_stand_idle',0,0.,0.),('travel','weapon_to_occ_idle',30,.48,1.),('reading','out_of_combat_stand_idle',0,1.,2.)]:
 rig.animation_data.action,rig.animation_data.action_slot=actions[clip];scene.frame_set(frame);apply36();pos=positions(u,guides(),t)
 for bone_name in ['neck_0','head','hand_R','iv_orb36_state',*reference['mapping'].values(),*names]:
  bone=rig.pose.bones[bone_name];bone.keyframe_insert('location',frame=frame);bone.keyframe_insert('rotation_quaternion',frame=frame);bone.keyframe_insert('scale',frame=frame)
 # Isolate the posed hero from subsequent orb frame sampling.
 rig.animation_data.action=None
 for p,(center,scale) in zip(props,pos):
  for obj in p['objects']:obj.hide_render=False
  sample=t*30%(p['end']-p['start'])+p['start'];scene.frame_set(math.floor(sample),subframe=sample%1);transform=Matrix.Translation(center)@Matrix.Scale(scale,4);p['arm'].matrix_world=transform@p['arm_bind'];p['mesh'].matrix_world=transform@p['mesh_bind']
 focus=Vector((0,0,1.02));cam.location=focus+Vector((2.6,-4.2,1.7));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.4;scene.render.filepath=str(ROOT/f'assets/rigged/previews/v36_orbs_{label}.png');bpy.ops.render.render(write_still=True)
print('READING ORB PREVIEWS SAVED',flush=True)
