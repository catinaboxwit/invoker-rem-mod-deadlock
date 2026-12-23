"""Compact orb layout at palm height, with stable centers during prop idles."""
import math
import bpy
from mathutils import Matrix, Vector


def arrange(candle_dimensions,last=696):
    scene=bpy.context.scene
    rig=bpy.data.objects['Rem_Rig']
    scene.frame_set(0)
    bpy.context.view_layer.update()
    palm=rig.matrix_world@((rig.pose.bones['hand_R'].head+rig.pose.bones['finger_middle_0_R'].head)*.5)
    anchor=bpy.data.objects['Orb_Claw_Anchor']
    # Keep the plane level with the palm, slightly in front of its surface.
    anchor.matrix_world=Matrix.Translation(palm+Vector((0,-.13,0)))
    bpy.context.view_layer.update()
    diameter=min(candle_dimensions)*.25
    separation=diameter+.012
    meshes=[]
    holders=[]
    for orb in ('Quas','Wex','Exort'):
        arm=bpy.data.objects['Orb_'+orb+'_Rig']
        holder=bpy.data.objects['Orb_'+orb+'_Orbit']
        # Stored target diameter makes rerunning the layout idempotent.
        previous=arm.get('layout_diameter',min(candle_dimensions)*.34)
        arm.matrix_basis=Matrix.Scale(diameter/previous,4)@arm.matrix_basis
        arm['layout_diameter']=diameter
        holder.animation_data_clear()
        meshes.append([o for o in bpy.data.collections['Quas Wex Exort - animated candle replacement'].objects
                       if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==arm for m in o.modifiers)])
        holders.append(holder)
    for frame in range(last+1):
        scene.frame_set(frame)
        for index,(holder,group) in enumerate(zip(holders,meshes)):
            phase=2*math.pi*frame/last
            # A row keeps every orb visible instead of placing the middle
            # one behind the other two. Slow breathing preserves clear gaps.
            target=Vector(((index-1)*(separation+.003*math.sin(phase)),0,0))
            bpy.context.view_layer.update()
            inverse=anchor.matrix_world.inverted()
            points=[]
            graph=bpy.context.evaluated_depsgraph_get()
            for mesh in group:
                obj=mesh.evaluated_get(graph)
                data=obj.to_mesh()
                transform=inverse@obj.matrix_world
                points.extend(transform@v.co for v in data.vertices)
                obj.to_mesh_clear()
            center=Vector([(min(p[i] for p in points)+max(p[i] for p in points))*.5 for i in range(3)])
            holder.location+=target-center
            holder.keyframe_insert('location',frame=frame)
    for holder in holders:
        holder.animation_data.action.name=holder.name+'_Palm_Level'
        bag=holder.animation_data.action.layers[0].strips[0].channelbag(holder.animation_data.action_slot)
        for curve in bag.fcurves:
            for key in curve.keyframe_points:key.interpolation='LINEAR'
    scene.frame_set(0)
    return {'height_above_palm':0,'forward_offset':.13,'layout':'palm-level row',
            'spacing_motion_amplitude':.003,'orb_diameter':diameter,
            'center_separation':separation,'nominal_gap':.012,'vertical_bob':0}
