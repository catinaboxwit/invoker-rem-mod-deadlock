"""Compare compiled Rem-driven posture with the original Persona idle."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1];exec((ROOT/'scripts/review_skeletal_book_v27.py').read_text().split('checks=[]')[0].replace('v27_','v30_'),globals())
rig.animation_data.action,rig.animation_data.action_slot=actions['weapon_stand_idle'];scene.frame_set(0);apply();names=['pelvis','spine_0','spine_1','spine_2','spine_3','neck_0','head']+[f'{n}_{s}' for s in ('L','R') for n in ('leg_upper','leg_lower','ankle','ball')];current={n:[list(row) for row in native_pose(n)] for n in names};originalrig=rig
path=ROOT/'assets/invoker_persona/idle_reference/invoker_idle.gltf';g=json.loads(path.read_text());before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(path));added=set(bpy.data.objects)-before;arm=next(o for o in added if o.type=='ARMATURE');acts={s.action.name:(s.action,s.action_slot) for t in arm.animation_data.nla_tracks for s in t.strips};arm.animation_data_clear();arm.animation_data_create();arm.animation_data.action,arm.animation_data.action_slot=acts['idle_anim'];scene.frame_set(0)
par={c:i for i,n in enumerate(g['nodes']) for c in n.get('children',[])};w={}
def loc(n):
 if 'matrix' in n:return Matrix([n['matrix'][i:i+4] for i in range(0,16,4)]).transposed()
 q=n.get('rotation',[0,0,0,1]);return Matrix.LocRotScale(Vector(n.get('translation',[0,0,0])),Quaternion((q[3],*q[:3])),Vector(n.get('scale',[1,1,1])))
def world(i):
 if i not in w:w[i]=(world(par[i]) if i in par else Matrix.Identity(4))@loc(g['nodes'][i])
 return w[i]
native={n['name']:Matrix.Rotation(math.pi/2,4,'X')@world(i) for i,n in enumerate(g['nodes']) if n.get('name') in arm.data.bones};display={b.name:arm.matrix_world@b.matrix_local for b in arm.data.bones};persona={n:arm.matrix_world@arm.pose.bones[n].matrix@display[n].inverted()@native[n] for n in names}
report={'current':current,'persona_idle':{n:[list(row) for row in m] for n,m in persona.items()},'persona_display_local_quaternions':{n:[arm.pose.bones[n].rotation_quaternion.x,arm.pose.bones[n].rotation_quaternion.y,arm.pose.bones[n].rotation_quaternion.z,arm.pose.bones[n].rotation_quaternion.w] for n in names},'persona_native_rest':{n:[list(row) for row in native[n]] for n in names}}
(ROOT/'config/v32_posture_reference.json').write_text(json.dumps(report,indent=2))
for n in names:print('POSTURE',n,'CURRENT',np.round(np.array(current[n])[:3,3],4).tolist(),'PERSONA',np.round(np.array(persona[n])[:3,3]*.44,4).tolist(),flush=True)
