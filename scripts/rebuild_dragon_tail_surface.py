"""Replace the stretched source fin section with a round skinned tail tube."""
import bpy,bmesh,json,math
import numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
rig=bpy.data.objects['Rem_Rig'];obj=bpy.data.objects['Forged_Dragon_Pillow'];mesh=obj.data
c=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text());names=c['skin_bones']
rig.data.pose_position='REST';rig.animation_data_clear()
tail_ids=set(json.loads((ROOT/'reports/dragon_tail_v5_weights.json').read_text())['tail_vertices'])
# Updating ShapeKey.data does not update Mesh.vertices. BMesh uses the latter
# for geometry, so synchronize the resized basis before building its seam.
for vertex,point in zip(mesh.vertices,mesh.shape_keys.key_blocks[0].data):vertex.co=point.co
mesh.update()
bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
deform=bm.verts.layers.deform.verify();uv=bm.loops.layers.uv.active
boundary={v for f in bm.faces if any(v.index in tail_ids for v in f.verts) for v in f.verts if v.index not in tail_ids}
sample=next(loop[uv].uv.copy() for v in boundary for loop in v.link_loops)
root=rig.data.bones[names[0]].matrix_local
keep={v for v in bm.verts if v.index in tail_ids and len(v[deform])==1 and v[deform].get(obj.vertex_groups[names[0]].index,0)>.999 and (root.inverted()@(rig.matrix_world.inverted()@obj.matrix_world@v.co)).x<0}
delete=[v for v in bm.verts if v.index in tail_ids and v not in keep]
bmesh.ops.delete(bm,geom=delete,context='VERTS')
bmesh.ops.remove_doubles(bm,verts=[v for v in boundary if v.is_valid],dist=1e-6)
boundary=[v for v in boundary if v.is_valid]
center=sum((v.co for v in boundary),Vector())/len(boundary)
cloud=np.array([list(v.co-center) for v in boundary]);_,vectors=np.linalg.eigh(cloud.T@cloud)
axis0=Vector(vectors[:,2]);axis1=Vector(vectors[:,1])
boundary.sort(key=lambda v:math.atan2((v.co-center).dot(axis1),(v.co-center).dot(axis0)))
count=len(boundary);matrices=[obj.matrix_world.inverted()@rig.matrix_world@rig.data.bones[n].matrix_local for n in names]
points=[m.translation for m in matrices];end_offset=center-points[-1]
groups=[obj.vertex_groups[n].index for n in names]
shapes=list(bm.verts.layers.shape.values())
rings=[];ring_ids=[];radii=[.0252,.0336,.0392,.0448,.07]
segments=40
for ring in range(segments+1):
    s=ring/segments*4;j=min(3,int(s));t=s-j
    p=points[j].lerp(points[j+1],t)
    if j==3:p+=end_offset*(t*t*(3-2*t))
    rotation=matrices[j].to_quaternion().slerp(matrices[j+1].to_quaternion(),t)
    y=rotation@Vector((0,1,0));z=rotation@Vector((0,0,1))
    radius=(radii[j]*(1-t)+radii[j+1]*t)*(1+.04*math.sin(ring*math.pi/2))
    row=[]
    for k in range(count):
        phi=math.tau*k/count
        if ring==segments:v=boundary[k]
        else:
            v=bm.verts.new(p+radius*(y*math.cos(phi)+z*math.sin(phi)))
            for layer in shapes:v[layer]=v.co.copy()
            v[deform][groups[j]]=1-t
            if t>1e-8:v[deform][groups[j+1]]=t
        row.append(v)
    rings.append(row)
# Connect the body boundary to the tube with its actual angle order. Pick
# the tube seam/orientation minimizing the last ring's connector distances.
previous=rings[-2]
choices=[]
for reverse in (False,True):
    row=list(reversed(boundary)) if reverse else boundary
    for offset in range(count):
        ordered=row[offset:]+row[:offset]
        choices.append((sum((a.co-b.co).length_squared for a,b in zip(previous,ordered)),ordered))
rings[-1]=min(choices,key=lambda x:x[0])[1]
for r in range(segments):
    for k in range(count):
        verts=[rings[r][k],rings[r][(k+1)%count],rings[r+1][(k+1)%count],rings[r+1][k]]
        face=bm.faces.new(verts);face.smooth=True
        for loop,(u,v) in zip(face.loops,((k/count,r/segments),((k+1)/count,r/segments),((k+1)/count,(r+1)/segments),(k/count,(r+1)/segments))):
            loop[uv].uv=(sample.x+.006*u,sample.y+.018*v)
cap=bm.faces.new(list(reversed(rings[0])));cap.smooth=True
for loop in cap.loops:loop[uv].uv=sample
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.verts.index_update()
ring_indices=[[v.index for v in row] for row in rings]
bm.to_mesh(mesh);bm.free();mesh.update()
for key in mesh.shape_keys.key_blocks:key.value=0
tail=[v.index for v in mesh.vertices if any(obj.vertex_groups[g.group].name!=names[-1] and g.weight>1e-8 for g in v.groups)]
c.update(tail_surface='Round tube with 40 longitudinal spans; body seam retained; grip tip placeholder',tail_ring_vertices=count,
         tail_mesh_vertices=len(tail),mesh_vertices=len(mesh.vertices),skin_aim_weight=1.,tail_body_bend_guard=True)
(ROOT/'config/runtime_dragon_drag.json').write_text(json.dumps(c,indent=2))
(ROOT/'reports/dragon_tail_v5_weights.json').write_text(json.dumps({'tail_vertices':tail,'rings':ring_indices,'new_method':c['tail_surface']},indent=2))
rig.data.pose_position='POSE';idle=bpy.data.actions['Invoker_Idle_Claw_Orbs'];rig.animation_data_create();rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0]
bpy.context.scene.frame_set(0);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/rigged/invoker_runtime_v5.blend'))
print('ROUND TAIL',count,'vertices per ring;',len(mesh.vertices),'total vertices;',len(keep),'source tip vertices retained',flush=True)
