"""Offline constraint preview using compiled rod limits, not Rubikon execution."""
import bpy,runpy,sys,json,re,subprocess,math
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
iterations=int(next((v.split('=',1)[1] for v in sys.argv if v.startswith('--iterations=')),'150'))
skip_render='--preview-no-render' in sys.argv
from runtime_common import parse_kv3
sys.argv.append('--no-render')
state=runpy.run_path(str(ROOT/'scripts/render_runtime_review.py'))
rig=state['source'];scene=bpy.context.scene
# Render the authored mesh so the native motion morphs can be previewed.
# Compiled mesh positions are compared separately by render_runtime_review.
for obj in state['objects']:
    if obj.type=='MESH':obj.hide_render=True
for obj in bpy.data.collections['Invoker on Rem'].objects:
    if obj.type=='MESH':obj.hide_render=False
dragon=bpy.data.objects['Forged_Dragon_Pillow']
life=json.loads((ROOT/'config/runtime_dragon_life.json').read_text())
text=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',r'C:\dev\tools\Reduced_CSDK_13\game\citadel_addons\invoker_rem\models\heroes_wip\familiar\familiar_wip.vmdl_c','-b','PHYS'],encoding='utf-8')
(ROOT/'reports/runtime_dragon_physics.txt').write_text(text)
fe=parse_kv3(re.sub(r'#\[.*?\]','[]',text.split('--- Data for block "PHYS" ---')[1],flags=re.S))['m_pFeModel']
config=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
version='v6' if config.get('tail_v6_length_factor') else 'v5' if config.get('tail_volume_support') else 'v4'
if version in ('v5','v6'):
    if scene.camera.data.type=='ORTHO':scene.camera.data.ortho_scale*=1.4
    else:scene.camera.data.lens*=.72
capture_steps={int(v) for v in next((arg.split('=',1)[1] for arg in sys.argv if arg.startswith('--capture=')),'60,84,108,144,168,210,260').split(',')}
names=[n+suffix for n in config['bones']+[p['name'] for p in config['body_probes']] for suffix in ('','_side')]
names.extend(n for n in fe['m_CtrlName'] if n.startswith('iv_guard_'))
indices=[fe['m_CtrlName'].index(n) for n in names];local={v:i for i,v in enumerate(indices)}
convert=Matrix.Rotation(-math.pi/2,4,'Z')
rest=[convert@Vector(fe['m_InitPose'][i][:3])/39.37007874 for i in indices]
mass=[fe['m_NodeInvMasses'][i] for i in indices]
radii=[fe['m_NodeCollisionRadii'][i-fe['m_nStaticNodes']]/39.37007874 if i>=fe['m_nStaticNodes'] else 0 for i in indices]
world_contacts=set(fe['m_WorldCollisionNodes'])
rods=[(local[r['nNode'][0]],local[r['nNode'][1]],r['flMinDist']/39.37007874,r['flMaxDist']/39.37007874) for r in fe['m_Rods'] if all(i in local for i in r['nNode'])]
root_rest=rig.matrix_world@rig.data.bones[names[0]].matrix_local
bone_rest={n:rig.matrix_world@rig.data.bones[n].matrix_local for n in config['bones']}
def frame(points,joint):
    direction=points[2*joint+2]-points[2*joint] if joint<4 else points[10]-points[8]
    z=direction.normalized();x=points[2*joint+1]-points[2*joint];x=(x-z*x.dot(z)).normalized()
    return Matrix((x,z.cross(x),z)).transposed()
frames=[frame(rest,i) for i in range(5)]
actor=rig.matrix_world.copy();idle=state['combined']
melee=next(a for a in bpy.data.actions if a.name.endswith('/melee_quick_1')).copy()
for curve in list(melee.layers[0].strips[0].channelbag(melee.slots[0]).fcurves):
    if 'balloon_attach' in curve.data_path:melee.layers[0].strips[0].channelbag(melee.slots[0]).fcurves.remove(curve)
p=None;previous=None;worst=0.;captures=[];geometry=[]
tail_ids=json.loads((ROOT/'reports/dragon_tail_v5_weights.json').read_text())['tail_vertices'] if version=='v5' else [v.index for v in dragon.data.vertices if any(dragon.vertex_groups[g.group].name!='iv_drag_tail0' and g.weight>1e-8 for g in v.groups)]
tail_set=set(tail_ids)
edges=[tuple(e.vertices) for e in dragon.data.edges if all(i in tail_set for i in e.vertices)]
rest_mesh=[dragon.matrix_world@v.co for v in dragon.data.vertices]
edge_lengths=[(rest_mesh[a]-rest_mesh[b]).length for a,b in edges]
ring_ids=json.loads((ROOT/'reports/dragon_tail_v5_weights.json').read_text()).get('rings',[])
def area(vertices,ids):
    total=Vector()
    for a,b in zip(ids,ids[1:]+ids[:1]):total+=vertices[a].cross(vertices[b])
    return total.length*.5
rest_areas=[area(rest_mesh,ids) for ids in ring_ids]
scene.render.resolution_x=700;scene.render.resolution_y=700;scene.cycles.samples=20
for step in range(281):
    t=step/60
    yaw=0 if t<1 else math.pi/2*min(1,(t-1)/.6) if t<1.8 else math.pi/2-math.pi*min(1,(t-1.8)/.8) if t<2.8 else -math.pi/2
    rig.matrix_world=Matrix.Rotation(yaw,4,'Z')@actor
    # Clear the previous emulated physics pose before evaluating animation.
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    action=idle if t<3 else melee
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    at=0 if t<3 else min(round((t-3)*30),round(melee.frame_range[1]))
    scene.frame_set(at);bpy.context.view_layer.update()
    phase=(t/(life['cycles']['idle' if t<1 else 'move']/30))%1*8
    for item in life['bank']:
        state_name='idle' if t<1 else 'move'
        weight=max(0,1-min(abs(phase-item['phase']),8-abs(phase-item['phase']))) if item['state']==state_name else 0
        dragon.data.shape_keys.key_blocks[item['name']].value=weight
    target=rig.matrix_world@rig.pose.bones[config['bones'][0]].matrix
    transform=target@root_rest.inverted()
    animated=[transform@v for v in rest]
    if p is None:p=[v.copy() for v in animated];previous=[v.copy() for v in p]
    old=[v.copy() for v in p]
    for i,index in enumerate(indices):
        if not mass[i]:p[i]=animated[i].copy();continue
        integrator=fe['m_NodeIntegrator'][index]
        velocity=(p[i]-previous[i])*math.exp(-integrator['flPointDamping']/60)
        p[i]+=velocity+Vector((0,0,-integrator['flGravity']/39.37007874/3600))
        p[i]=p[i].lerp(animated[i],integrator['flAnimationVertexAttraction']*.5)
    for iteration in range(iterations):
        for a,b,low,high in rods:
            delta=p[b]-p[a];distance=delta.length;total=mass[a]+mass[b]
            if not total or distance<1e-9:continue
            error=distance-max(low,min(high,distance))
            correction=delta*(error/(distance*total))
            p[a]+=correction*mass[a];p[b]-=correction*mass[b]
        for i,index in enumerate(indices):
            if index in world_contacts and mass[i] and p[i].z<radii[i]:p[i].z=radii[i]
    previous=old
    desired_parents={config['bones'][0]:rig.pose.bones[config['bones'][0]].matrix.copy()}
    for i,name in enumerate(config['bones'][1:],1):
        rotation=frame(p,i)@frames[i].inverted()@bone_rest[name].to_3x3()
        desired=rotation.to_4x4();desired.translation=p[2*i]
        local_pose=rig.matrix_world.inverted()@desired;bone=rig.data.bones[name]
        rig.pose.bones[name].matrix_basis=bone.convert_local_to_pose(local_pose,bone.matrix_local,
            parent_matrix=desired_parents[bone.parent.name],parent_matrix_local=bone.parent.matrix_local,invert=True)
        desired_parents[name]=local_pose
    bpy.context.view_layer.update()
    if config.get('skin_bones'):
        parent=rig.pose.bones['hand_L'].matrix.copy()
        for i,(name,driver) in enumerate(zip(config['skin_bones'],config['bones'])):
            bone=rig.data.bones[name];local=bone.parent.matrix_local.inverted()@bone.matrix_local
            current=parent@local
            if config.get('skin_drive_mode')=='aim' and i<4:
                target_name=config['bones'][i+1] if i<4 else config['body_probes'][0]['name']
                direction=(rig.pose.bones[target_name].matrix.translation-current.translation).normalized()
                up=parent.to_quaternion()@Vector((0,1,0));up=(up-direction*up.dot(direction)).normalized()
                aim=Matrix((direction,up,direction.cross(up))).transposed().to_quaternion()
                rotation=current.to_quaternion().slerp(aim,config.get('skin_aim_weight',1.))
            else:
                weight=1. if i in (0,4) else config['skin_orient_weight']
                rotation=current.to_quaternion().slerp(rig.pose.bones[driver].matrix.to_quaternion(),weight)
            desired=rotation.to_matrix().to_4x4();desired.translation=current.translation
            rig.pose.bones[name].matrix_basis=bone.convert_local_to_pose(desired,bone.matrix_local,
                parent_matrix=parent,parent_matrix_local=bone.parent.matrix_local,invert=True)
            parent=desired
        bpy.context.view_layer.update()
        for h in config.get('twist_helpers',[]):
            a=rig.pose.bones[h['left']].matrix.copy();b=rig.pose.bones[h['right']].matrix.copy()
            rest_a=rig.data.bones[h['left']].matrix_local.to_quaternion();rest_b=rig.data.bones[h['right']].matrix_local.to_quaternion()
            target=b.to_quaternion()@rest_b.inverted()@rest_a
            rotation=a.to_quaternion().slerp(target,h['t'])
            desired=rotation.to_matrix().to_4x4();desired.translation=a.translation.lerp(b.translation,h['t'])
            bone=rig.data.bones[h['name']]
            rig.pose.bones[h['name']].matrix_basis=bone.convert_local_to_pose(desired,bone.matrix_local,
                parent_matrix=a,parent_matrix_local=bone.parent.matrix_local,invert=True)
        bpy.context.view_layer.update()
    # Emulate only the existing orb anchor, independent of the drag solver.
    rig.pose.bones['balloon_attach'].matrix=rig.pose.bones['hand_R'].matrix.copy()
    bpy.context.view_layer.update()
    length_error=max(abs((p[2*i+2]-p[2*i]).length/config['tail_segment_lengths_m'][i]-1) for i in range(4))
    worst=max(worst,length_error)
    evaluated=dragon.evaluated_get(bpy.context.evaluated_depsgraph_get());data=evaluated.to_mesh()
    vertices=[evaluated.matrix_world@v.co for v in data.vertices]
    ratios=[(vertices[a]-vertices[b]).length/d for (a,b),d in zip(edges,edge_lengths) if d>1e-5]
    areas=[area(vertices,ids)/a for ids,a in zip(ring_ids,rest_areas)]
    evaluated.to_mesh_clear()
    render_names=config.get('skin_bones',config['bones'])
    render_error=max(abs((rig.pose.bones[b].head-rig.pose.bones[a].head).length/d-1) for a,b,d in zip(render_names,render_names[1:],config['tail_segment_lengths_m']))
    geometry.append({'step':step,'min_tail_edge_ratio':min(ratios),'max_tail_edge_ratio':max(ratios),'segment_error':length_error,'render_segment_error':render_error})
    worst_edge=max(((vertices[a]-vertices[b]).length/d,a,b,d) for (a,b),d in zip(edges,edge_lengths) if d>1e-5)
    geometry[-1]['worst_edge']={'ratio':worst_edge[0],'vertices':list(worst_edge[1:3]),'rest_m':worst_edge[3],'deformed_m':worst_edge[0]*worst_edge[3]}
    if areas:geometry[-1].update(min_ring_area_ratio=min(areas),max_ring_area_ratio=max(areas))
    if step in capture_steps:
        path=ROOT/f'assets/rigged/previews/dragon_{version}_drag_{step:03}.png'
        if not skip_render:scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        captures.append({'step':step,'seconds':t,'yaw_degrees':math.degrees(yaw),'relative_length_error':length_error,'path':str(path.relative_to(ROOT))})
report={'scope':'Offline PBD approximation using compiled distances/collisions. Not the live Rubikon solver.',
        'iterations':iterations,'worst_relative_tail_segment_error':worst,'captures':captures if not skip_render else [],'game_tested':False}
report.update(min_tail_edge_ratio=min(r['min_tail_edge_ratio'] for r in geometry),max_tail_edge_ratio=max(r['max_tail_edge_ratio'] for r in geometry),geometry=geometry)
report['worst_render_segment_error']=max(r['render_segment_error'] for r in geometry)
if ring_ids:
    report['minimum_cross_section_area_ratio']=min(r['min_ring_area_ratio'] for r in geometry)
    report['maximum_cross_section_area_ratio']=max(r['max_ring_area_ratio'] for r in geometry)
    report['round_tail_shape_checks_passed']=report['minimum_cross_section_area_ratio']>.85 and report['worst_render_segment_error']<.0001
    assert report['round_tail_shape_checks_passed'],{k:v for k,v in report.items() if k not in ('geometry','captures')}
report_name=f'dragon_{version}_drag_solver_{iterations}.json' if skip_render else f'dragon_{version}_drag_preview.json'
(ROOT/'reports'/report_name).write_text(json.dumps(report,indent=2))
print('DRAG CONSTRAINT PREVIEW',json.dumps({k:v for k,v in report.items() if k!='geometry'}),flush=True)
