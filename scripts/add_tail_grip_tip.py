"""Close the hand end with a short rigid taper extending through the grip."""
import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
rig=bpy.data.objects['Rem_Rig'];obj=bpy.data.objects['Forged_Dragon_Pillow'];mesh=obj.data
c=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text());meta=json.loads((ROOT/'reports/dragon_tail_v5_weights.json').read_text())
bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table();ids=set(meta['rings'][0]);row=[bm.verts[i] for i in meta['rings'][0]]
caps=[f for f in bm.faces if set(v.index for v in f.verts)<=ids]
uv=bm.loops.layers.uv.active;sample=caps[0].loops[0][uv].uv.copy()
bmesh.ops.delete(bm,geom=caps,context='FACES_ONLY')
deform=bm.verts.layers.deform.verify();shapes=list(bm.verts.layers.shape.values());group=obj.vertex_groups[c['skin_bones'][0]].index
m=obj.matrix_world.inverted()@rig.matrix_world@rig.data.bones[c['skin_bones'][0]].matrix_local;q=m.to_quaternion();count=len(row)
for length,radius in ((.022,.019),(.045,.011),(.065,.0015)):
    next_row=[]
    for k in range(count):
        phi=math.tau*k/count;v=bm.verts.new(m.translation+q@Vector((-length,radius*math.cos(phi),radius*math.sin(phi))))
        v[deform][group]=1.
        for layer in shapes:v[layer]=v.co.copy()
        next_row.append(v)
    for k in range(count):
        f=bm.faces.new((row[(k+1)%count],row[k],next_row[k],next_row[(k+1)%count]));f.smooth=True
        for loop in f.loops:loop[uv].uv=sample+Vector((.001*math.cos(k),.001*math.sin(k)))
    row=next_row
f=bm.faces.new(row);f.smooth=True
for loop in f.loops:loop[uv].uv=sample
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update()
body=c['skin_bones'][-1]
meta['tail_vertices']=[v.index for v in mesh.vertices if any(obj.vertex_groups[g.group].name!=body and g.weight>1e-8 for g in v.groups)]
c.update(mesh_vertices=len(mesh.vertices),tail_mesh_vertices=len(meta['tail_vertices']),grip_tip_extension_m=.065,grip_tip_rebuilt=True,tail_grip_tip_length_preserved=False,
         tail_surface='Round tube with 40 longitudinal spans; body seam retained; new tapered grip tip')
(ROOT/'config/runtime_dragon_drag.json').write_text(json.dumps(c,indent=2));(ROOT/'reports/dragon_tail_v5_weights.json').write_text(json.dumps(meta,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v5.blend'))
print('GRIP TIP',.065,'m; body vertices unchanged;',len(mesh.vertices),'total vertices',flush=True)
