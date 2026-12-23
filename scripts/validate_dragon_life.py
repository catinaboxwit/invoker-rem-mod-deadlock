"""Validate source and compiled guide rotations against native morph constraints."""
import bpy,json,math,subprocess
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
life=json.loads((ROOT/'config/runtime_dragon_life.json').read_text())
source=bpy.data.objects['Rem_Rig'];dragon=bpy.data.objects['Forged_Dragon_Pillow']
source.animation_data_clear()
before=set(bpy.data.objects);old_actions=set(bpy.data.actions)
path=ROOT/'assets/compiled_review/dragon_driver_source.gltf'
with (ROOT/'reports/dragon_driver_export.log').open('w',encoding='utf-8') as log:
    subprocess.run([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',r'C:\dev\tools\Reduced_CSDK_13\game\citadel_addons\invoker_rem\models\heroes_wip\familiar\familiar_wip.vmdl_c','-o',str(path),'-d','--gltf_export_format','gltf','--gltf_export_animations','--gltf_animation_list','dragon_idle,dragon_move'],stdout=log,stderr=subprocess.STDOUT,check=True)
document=json.loads(path.read_text())
for animation in document['animations']:animation['name']=animation['name'].replace('\\','/').split('/')[-1]
short=path.with_name('dragon_driver_review.gltf');short.write_text(json.dumps(document))
bpy.ops.import_scene.gltf(filepath=str(short),bone_heuristic='BLENDER')
compiled=next(o for o in set(bpy.data.objects)-before if o.type=='ARMATURE')
print('IMPORTED ACTIONS',[(a.name,[s.identifier for s in a.slots]) for a in set(bpy.data.actions)-old_actions],flush=True)
rows=[]
for label,rig,action_prefix in [('source',source,'Dragon_Alive_'),('compiled',compiled,'dragon_')]:
    rig.animation_data_clear();rig.animation_data_create()
    for state in ('idle','move'):
        action=next(a for a in bpy.data.actions if a.name in (action_prefix+state.title(),action_prefix+state))
        rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        first,last=action.frame_range;worst=0.;minimum=1.;maximum=0.
        for step in range(81):
            bpy.context.scene.frame_set(round(first+(last-first)*step/80))
            bpy.context.view_layer.update();sums={'idle':0.,'move':0.}
            for item in life['bank']:
                bone=rig.pose.bones[item['guide_bone']];target=rig.pose.bones[item['target_bone']]
                direction=(target.matrix.translation-bone.matrix.translation).normalized()
                rotation=bone.matrix.to_quaternion()
                angle=math.degrees(direction.angle(rotation@Vector((0,0,1))))
                value=max(0,min(1,1-angle/90))
                value+=abs(direction.dot(rotation@Vector((0,1,0))))*(1-value)
                sums[item['state']]+=value;minimum=min(minimum,value);maximum=max(maximum,value)
            worst=max(worst,abs(sums[state]-1),abs(sums['move' if state=='idle' else 'idle']))
        print('GUIDE CHECK',label,state,worst,flush=True)
        if worst>=.015:
            for item in life['bank']:
                b=rig.pose.bones[item['guide_bone']];p=rig.pose.bones[item['target_bone']]
                d=(p.matrix.translation-b.matrix.translation).normalized();q=b.matrix.to_quaternion()
                print(item['name'],math.degrees(d.angle(q@Vector((0,0,1)))),d.dot(q@Vector((0,1,0))),list(b.location),flush=True)
        assert worst<.015,(label,state,worst)
        rows.append({'data':label,'state':state,'samples':81,'worst_weight_sum_error':worst,'minimum_weight':minimum,'maximum_weight':maximum})
keys=dragon.data.shape_keys.key_blocks
assert max((v.co-k.co).length for v,k in zip(dragon.data.vertices,keys[0].data))<1e-6,'Mesh and shape-key basis disagree'
assert all(item['name'] in keys for item in life['bank'])
config=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
body_name=config.get('skin_bones',config['bones'])[-1]
tail=[v.index for v in dragon.data.vertices if any(dragon.vertex_groups[g.group].name!=body_name and g.weight>1e-8 for g in v.groups)]
tail_motion=max((keys[item['name']].data[i].co-keys[0].data[i].co).length for item in life['bank'] for i in tail)
assert tail_motion<1e-7,tail_motion
result={'passed':True,'guide_validation':rows,'tail_vertices':len(tail),'maximum_tail_morph_displacement_m':tail_motion,'game_tested':False}
(ROOT/'reports/dragon_life_audit.json').write_text(json.dumps(result,indent=2))
print('DRAGON LIFE AUDIT',json.dumps(result),flush=True)
