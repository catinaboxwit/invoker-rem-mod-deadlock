"""Keep run pelvis height continuous while retaining grounded stance feet."""
import bpy,json,math,ast
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];scene=bpy.context.scene;rig=bpy.data.objects['Rem_Rig'];body=bpy.data.objects['Invoker_Body']
world=rig.matrix_world.copy();inverse=world.inverted();foot_ids={}
for side in ('L','R'):
    groups={g.index for g in body.vertex_groups if g.name in ('ankle_'+side,'ball_'+side,'ball_end_'+side)}
    foot_ids[side]=[v.index for v in body.data.vertices if sum(a.weight for a in v.groups if a.group in groups)>.95]
# Reuse only the already-validated kinematic functions, without executing the
# avatar builder or rescaling the tail a second time.
tree=ast.parse((ROOT/'scripts/build_runtime_v6.py').read_text())
names={'activate','evaluate','set_world','planted_target','solve_leg'}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),'<foot plant helpers>','exec'))
report=[]
for i in range(1,7):
    action=bpy.data.actions[f'Invoker_Run_{i:02}'];first,last=map(round,action.frame_range);heights=[];targets_by_frame=[]
    for f in range(first,last+1):
        activate(action,f);heights.append((world@rig.pose.bones['pelvis'].matrix).translation.z);points=evaluate()
        targets_by_frame.append({s:(world@rig.pose.bones['ankle_'+s].matrix).copy() for s in ('L','R') if abs(min(p.z for p in points[s]))<.003})
    if max(heights)-min(heights)>.3:
        report.append({'action':action.name,'mode':'Preserve authored hopping arc','height_range_m':max(heights)-min(heights)})
        print('PRESERVED HOPPING GAIT',action.name,flush=True)
        continue
    # A cyclic lower envelope bounds vertical velocity without lifting the
    # pelvis beyond a pose whose planted foot was already reachable.
    count=len(heights);rate=.015
    smooth=[min(z+rate*min(abs(j-k),count-abs(j-k)) for k,z in enumerate(heights)) for j in range(count)]
    contacts=0;worst=0.
    for f in range(first,last+1):
        index=f-first;activate(action,f);m=world@rig.pose.bones['pelvis'].matrix;m.translation.z=smooth[index];set_world('pelvis',m)
        targets=targets_by_frame[index]
        for s,target in targets.items():solve_leg(s,target)
        values=evaluate()
        for s in targets:worst=max(worst,abs(min(p.z for p in values[s])));contacts+=1
        changed=['pelvis']+[b+'_'+s for s in targets for b in ('leg_upper','leg_lower','ankle')]
        for n in changed:
            p=rig.pose.bones[n];p.rotation_mode='QUATERNION'
            for attr in ('location','rotation_quaternion','scale'):p.keyframe_insert(attr,frame=f,group=n)
    assert worst<.003,(action.name,worst)
    step=max(abs(a-b) for a,b in zip(smooth,smooth[1:]+smooth[:1]));assert step<=rate+1e-6
    report.append({'action':action.name,'planted_samples':contacts,'max_sole_error_m':worst,'max_pelvis_step_m':step,'previous_height_range_m':max(heights)-min(heights)})
    print('SMOOTH RUN',report[-1],flush=True)
(ROOT/'reports/v6_smooth_run_plant.json').write_text(json.dumps({'passed':True,'actions':report},indent=2))
activate(bpy.data.actions['Invoker_Idle_Claw_Orbs'],0);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v6.blend'))
