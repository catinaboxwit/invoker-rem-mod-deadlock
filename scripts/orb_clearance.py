"""Conservative separating-plane clearance between animated orbs and right hand."""
import json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector


def secure(margin=.015):
    scene=bpy.context.scene
    rig=bpy.data.objects['Rem_Rig']
    body=bpy.data.objects['Invoker_Body']
    anchor=bpy.data.objects['Orb_Claw_Anchor']
    default=bpy.data.actions['Invoker_Idle_Claw_Orbs']
    relevant={g.index for g in body.vertex_groups if g.name=='hand_R' or (g.name.startswith('finger_') and g.name.endswith('_R'))}
    selected={v.index for v in body.data.vertices if any(g.group in relevant and g.weight>.01 for g in v.groups)}
    # Include boundary faces so blended wrist/finger edges are covered.
    vertices=set(selected)
    for p in body.data.polygons:
        if any(i in selected for i in p.vertices):vertices.update(p.vertices)
    hand_min=float('inf')
    samples=0
    actions=[a for a in bpy.data.actions if a.slots and ('face_profile' in a or a.name.startswith(('Invoker_Run_','Invoker_Ranged_','models/heroes_wip/familiar/clips/')) or a==default or a.name=='Invoker_Facial_Action_Showcase')]
    for action in actions:
        rig.animation_data_clear()
        for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
        rig.animation_data_create()
        rig.animation_data.action=action
        rig.animation_data.action_slot=action.slots[0]
        for frame in range(round(action.frame_range[0]),round(action.frame_range[1])+1):
            scene.frame_set(frame)
            obj=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh=obj.to_mesh()
            transform=anchor.matrix_world.inverted()@obj.matrix_world
            hand_min=min(hand_min,min((transform@mesh.vertices[i].co).y for i in vertices))
            obj.to_mesh_clear()
            samples+=1
    rig.animation_data_clear()
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    rig.animation_data_create()
    rig.animation_data.action=default
    rig.animation_data.action_slot=default.slots[0]
    orb_max=-float('inf')
    props=bpy.data.collections['Quas Wex Exort - animated candle replacement']
    for frame in range(697):
        scene.frame_set(frame)
        inverse=anchor.matrix_world.inverted()
        graph=bpy.context.evaluated_depsgraph_get()
        for obj in [o.evaluated_get(graph) for o in props.objects if o.type=='MESH']:
            mesh=obj.to_mesh()
            transform=inverse@obj.matrix_world
            orb_max=max(orb_max,max((transform@v.co).y for v in mesh.vertices))
            obj.to_mesh_clear()
    shift=max(0,orb_max+margin-hand_min)
    scene.frame_set(0)
    bpy.context.view_layer.update()
    anchor.matrix_world=anchor.matrix_world@Matrix.Translation((0,-shift,0))
    anchor['hand_clearance_margin']=margin
    anchor['additional_forward_clearance']=shift
    return {'hand_vertices':len(vertices),'body_actions':len(actions),'body_frames':samples,
            'orb_frames':697,'previous_separating_gap':hand_min-orb_max,
            'additional_forward_offset':shift,'guaranteed_separating_gap':hand_min+shift-orb_max,
            'requested_margin':margin,'method':'Swept vertex bounds in hand-attached anchor coordinates; separate every hand pose from every orb pose.',
            'scope':'Saved animation frames; runtime retargeting and interpolation require game verification.'}
