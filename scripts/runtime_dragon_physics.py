"""Retarget Tidehunter's two-rail offhand rope to anatomical dragon bones."""
import json,math
import importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def append_dragon_bone_nodes(nodes):
    spec=importlib.util.spec_from_file_location('drag_dmx',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    data=module.load(str(ROOT/'staging/content/models/invoker_rem/invoker_rem_body.dmx'))
    joints={e.name:e for e in data.elements if e.type=='DmeJoint'}
    def bone_node(name):
        joint=joints[name];transform=joint['transform'];x,y,z,w=transform['orientation']
        m00=1-2*(y*y+z*z);m01=2*(x*y-z*w);m10=2*(x*y+z*w);m11=1-2*(x*x+z*z)
        m20=2*(x*z-y*w);m21=2*(y*z+x*w);m22=1-2*(x*x+y*y)
        pitch=math.asin(max(-1,min(1,-m20)))
        yaw=math.atan2(m10,m00) if abs(math.cos(pitch))>1e-9 else math.atan2(-m01,m11)
        roll=math.atan2(m21,m22) if abs(math.cos(pitch))>1e-9 else 0
        return {'_class':'Bone','name':name,'origin':list(transform['position']),
                'angles':[math.degrees(v) for v in (pitch,yaw,roll)],'do_not_discard':True,
                'children':[bone_node(c.name) for c in joint.get('children',[]) if c.type=='DmeJoint' and c.name.startswith(('iv_drag_','iv_tail_skin_','iv_tail_round_'))]}
    from runtime_common import walk
    hand=next(n for root in nodes if root['_class']=='Skeleton' for n in walk(root) if n.get('name')=='hand_L')
    hand.setdefault('children',[]).append(bone_node('iv_drag_tail4'))
    config=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
    if config.get('skin_bones'):
        hand['children'].append(bone_node(config['skin_bones'][0]))
        constraints=next(n for root in nodes for n in walk(root) if n.get('_class')=='AnimConstraintList')['children']
        for i,(skin,driver) in enumerate(zip(config['skin_bones'],config['bones'])):
            # Position comes only from the parent render bone and bind offset.
            # Rotation is the only simulated property allowed into the skin.
            position=list(joints[skin]['transform']['position'])
            constraints.append({'_class':'AnimConstraintPoint','children':[
                {'_class':'AnimConstraintSlave','parent_bone':skin,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},
                {'_class':'AnimConstraintBoneInput','parent_bone':config['skin_bones'][i-1] if i else 'hand_L','weight':1.,'relative_origin':position,'relative_angles':[0.,0.,0.]}]})
            if config.get('skin_drive_mode')=='aim' and i<4:
                target=config['bones'][i+1] if i<4 else config['body_probes'][0]['name']
                constraints.append({'_class':'AnimConstraintAim','aim_offset':[0.,90.,90.],'up_type':3,'up_vector':[0.,1.,0.],
                    'children':[{'_class':'AnimConstraintSlave','parent_bone':skin,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},
                                {'_class':'AnimConstraintBoneInput','parent_bone':target,'weight':config.get('skin_aim_weight',1.),'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]}]})
            else:
                constraints.append({'_class':'AnimConstraintOrient','children':[
                    {'_class':'AnimConstraintSlave','parent_bone':skin,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},
                    {'_class':'AnimConstraintBoneInput','parent_bone':driver,'weight':1. if i in (0,4) else config['skin_orient_weight'],'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]}]})
        def slave(name):return {'_class':'AnimConstraintSlave','parent_bone':name,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]}
        def target(name,weight=1.,angles=None):return {'_class':'AnimConstraintBoneInput','parent_bone':name,'weight':weight,'relative_origin':[0.,0.,0.],'relative_angles':angles or [0.,0.,0.]}
        for h in config.get('twist_helpers',[]):
            constraints.append({'_class':'AnimConstraintPoint','children':[slave(h['name']),target(h['left'],1-h['t']),target(h['right'],h['t'])]})
            # Explicit reset avoids relying on descendant propagation tolerances.
            constraints.append({'_class':'AnimConstraintOrient','children':[slave(h['name']),target(h['left'])]})
            # Offset aligns bind frames; only the deformation rotations blend.
            constraints.append({'_class':'AnimConstraintOrient','children':[slave(h['name']),target(h['right'],h['t'],h['offset_angles'])]})

def dragon_physics():
    config=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
    original=json.loads((ROOT/'assets/tidehunter/extracted/tidehunter_original_physics.json').read_text())
    indices=[i for i,n in enumerate(original['m_CtrlName']) if n.startswith('fish_')]
    remap={old:new for new,old in enumerate(indices)}
    nodes=[]
    solid=config.get('tail_volume_support',False)
    rail=config.get('tail_support_width_source_units',.8) if solid else .8
    # CSDK 13 rebases rod endpoints, but ImportedCloth.m_nParent addresses
    # the combined pre-sort node table. Collision anchors precede this import.
    garment=json.loads((ROOT/'config/runtime_garments.json').read_text())
    parent_offset=len({c['parent'] for c in garment.get('colliders',[])})
    for index,old_index in enumerate(indices):
        joint,side=divmod(index,2)
        transform=config['native_transforms'][joint].copy()
        if side:transform[1]-=rail
        dynamic=joint>0
        row={'m_Name':config['bones'][joint]+('_side' if side else ''),
             'm_Transform':transform,'m_bSimulated':dynamic,'m_bFreeRotation':False,
             'm_flMass':[1.,1.,1.5,2.,10.][joint],
             'm_Integrator':original['m_NodeIntegrator'][old_index].copy()}
        if side:row.update(m_nParent=parent_offset+index-1,m_bVirtual=True,m_bOsOffset=True)
        elif joint:row['m_nParent']=parent_offset+index-2
        if dynamic:
            row.update(m_bNeedsWorldCollision=True,m_flWorldFriction=.05,m_flGroundFriction=.25,
                       m_flCollisionRadius=(config.get('tail_collision_radii_m',[.018,.024,.028,.032,.015])[joint])*39.37007874)
            row['m_Integrator']['flAnimationVertexAttraction']=[0.,.15,.08,.04,.02][joint]
        nodes.append(row)
    for probe in config['body_probes']:
        index=len(nodes)
        for side in (0,1):
            transform=probe['native_transform'].copy()
            if side:transform[1]-=rail
            nodes.append({'m_Name':probe['name']+('_side' if side else ''),'m_Transform':transform,
                'm_bSimulated':True,'m_bFreeRotation':False,'m_flMass':8.,
                'm_nParent':parent_offset+index if side else (parent_offset+8 if probe['name'].endswith('front') else -1),
                'm_bVirtual':bool(side),'m_bOsOffset':bool(side),
                'm_Integrator':{'flPointDamping':.9,'flAnimationForceAttraction':0.,'flAnimationVertexAttraction':.01,'flGravity':459.},
                'm_bNeedsWorldCollision':True,'m_flWorldFriction':.05,'m_flGroundFriction':.25,
                'm_flCollisionRadius':.012*39.37007874 if config.get('body_guards') else probe['radius_source_units']})
    body_guard_indices=[]
    for guard in config.get('body_guards',[]):
        body_guard_indices.append(len(nodes))
        nodes.append({'m_Name':guard['name'],'m_Transform':guard['native_transform'],'m_bVirtual':True,'m_bOsOffset':False,
            'm_bSimulated':True,'m_nParent':-1,'m_flMass':4. if solid else 1.,'m_bFreeRotation':False,
            'm_Integrator':{'flPointDamping':1.2,'flAnimationForceAttraction':0.,'flAnimationVertexAttraction':.01,'flGravity':459.},
            'm_bNeedsWorldCollision':True,'m_flCollisionRadius':guard['radius_m']*39.37007874,'m_flWorldFriction':.05,'m_flGroundFriction':.3})
    tail_mid_indices=[]
    for i in range(4):
        a,b=nodes[2*i]['m_Transform'],nodes[2*i+2]['m_Transform']
        transform=[(x+y)/2 for x,y in zip(a[:3],b[:3])]+a[3:]
        tail_mid_indices.append(len(nodes))
        radius=max(config.get('tail_collision_radii_m',[.018,.024,.028,.032,.015])[i:i+2])
        nodes.append({'m_Name':f'iv_guard_tail_mid_{i}','m_Transform':transform,'m_bVirtual':True,'m_bOsOffset':False,
            'm_bSimulated':True,'m_nParent':-1,'m_flMass':1.,'m_bFreeRotation':False,
            'm_Integrator':{'flPointDamping':.9,'flAnimationForceAttraction':0.,'flAnimationVertexAttraction':.03,'flGravity':459.},
            'm_bNeedsWorldCollision':True,'m_flCollisionRadius':radius*39.37007874,'m_flWorldFriction':.05,'m_flGroundFriction':.25})
    rods=[]
    for original_rod in original['m_Rods']:
        a,b=original_rod['nNode']
        if a not in remap or b not in remap:continue
        a,b=remap[a],remap[b]
        distance=math.dist(nodes[a]['m_Transform'][:3],nodes[b]['m_Transform'][:3])
        rods.append({'m_nNodes':[a,b],'m_bExplicitLength':True,'m_flLength':distance,
                     'm_flContractionFactor':1.,'m_flRelaxationFactor':1.})
    # Limit folding with two-joint spans while retaining the source curve.
    # The original Tide fish permits 95% contraction; that is inappropriate
    # for a thin dragon tail, so segment lengths here are fixed.
    for side in (0,1):
        for joint in range(3):
            a,b=joint*2+side,(joint+2)*2+side
            lengths=[math.dist(nodes[x]['m_Transform'][:3],nodes[y]['m_Transform'][:3]) for x,y in ((a,a+2),(a+2,b))]
            u=[nodes[a+2]['m_Transform'][k]-nodes[a]['m_Transform'][k] for k in range(3)]
            v=[nodes[b]['m_Transform'][k]-nodes[a+2]['m_Transform'][k] for k in range(3)]
            angle=math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(u,v))/math.prod(lengths)))))
            limit=min(80,max(35,angle+15))
            minimum=math.sqrt(sum(v*v for v in lengths)+2*math.prod(lengths)*math.cos(math.radians(limit)))
            maximum=sum(lengths)
            rods.append({'m_nNodes':[a,b],'m_bExplicitLength':True,'m_flLength':maximum,
                         'm_flContractionFactor':minimum/maximum,'m_flRelaxationFactor':1.})
    # Loose diagonal braces damp rail twisting without freezing turn lag.
    for joint in range(4):
        for a,b in ((2*joint,2*joint+3),(2*joint+1,2*joint+2)):
            distance=math.dist(nodes[a]['m_Transform'][:3],nodes[b]['m_Transform'][:3])
            rods.append({'m_nNodes':[a,b],'m_bExplicitLength':True,'m_flLength':distance*1.10,
                         'm_flContractionFactor':.90/1.10,'m_flRelaxationFactor':1.})
    # A rigid body supported at its pelvis, middle and head can roll onto the
    # floor without folding the dragon or demanding an oversized pivot sphere.
    body_indices=list(range(8,14))
    existing={tuple(sorted(r['m_nNodes'])) for r in rods}
    for a in body_indices:
        for b in body_indices:
            if a>=b or (a,b) in existing:continue
            distance=math.dist(nodes[a]['m_Transform'][:3],nodes[b]['m_Transform'][:3])
            rods.append({'m_nNodes':[a,b],'m_bExplicitLength':True,'m_flLength':distance,
                         'm_flContractionFactor':1.,'m_flRelaxationFactor':1.})
    def rod(a,b,minimum,maximum):
        rods.append({'m_nNodes':[a,b],'m_bExplicitLength':True,'m_flLength':maximum,
                     'm_flContractionFactor':minimum/maximum,'m_flRelaxationFactor':1.})
    for guard in body_guard_indices:
        for reference in body_indices:
            distance=math.dist(nodes[guard]['m_Transform'][:3],nodes[reference]['m_Transform'][:3]);rod(guard,reference,distance,distance)
    for i,mid in enumerate(tail_mid_indices):
        for end in (2*i,2*i+2):
            distance=math.dist(nodes[mid]['m_Transform'][:3],nodes[end]['m_Transform'][:3]);rod(mid,end,distance,distance)
    # Surface guards exclude the attached base but protect the rest of the tail
    # against the swept, animated dragon body. Rest-compatible minima avoid a
    # collision proxy forcing the initially fitted shape to explode apart.
    protected=list(range(0,6))+tail_mid_indices[:3]
    for tail in protected:
        for guard in body_guard_indices:
            radius=nodes[guard]['m_flCollisionRadius']+nodes[tail].get('m_flCollisionRadius',.7)+.008*39.37007874
            rest=math.dist(nodes[tail]['m_Transform'][:3],nodes[guard]['m_Transform'][:3])
            minimum=min(radius,rest*.98)
            rod(tail,guard,minimum,max(80.,rest*1.5))
    for a in range(0,8,2):
        for b in range(a+4,10,2):
            minimum=nodes[a].get('m_flCollisionRadius',.7)+nodes[b].get('m_flCollisionRadius',.7)+.3
            rest=math.dist(nodes[a]['m_Transform'][:3],nodes[b]['m_Transform'][:3])
            rod(a,b,min(minimum,rest*.98),max(80.,rest*1.5))
    if config.get('tail_body_bend_guard'):
        # The heavy torso must not fold back through its own tail attachment.
        for a,middle,b in ((6,8,10),(7,9,11)):
            u=[nodes[middle]['m_Transform'][k]-nodes[a]['m_Transform'][k] for k in range(3)]
            v=[nodes[b]['m_Transform'][k]-nodes[middle]['m_Transform'][k] for k in range(3)]
            l0=math.sqrt(sum(x*x for x in u));l1=math.sqrt(sum(x*x for x in v))
            angle=math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(u,v))/(l0*l1)))))
            limit=max(angle+5,min(85,max(45,angle+20)))
            low=math.sqrt(l0*l0+l1*l1+2*l0*l1*math.cos(math.radians(limit)))
            rod(a,b,low,l0+l1)
    volume_indices=[]
    if solid:
        # A third rail makes each station a triangle rather than a line.
        # Its two fixed cross-section edges prevent the support from flattening.
        for joint in range(5):
            a=nodes[2*joint]['m_Transform'][:3]
            b=nodes[2*joint+2]['m_Transform'][:3] if joint<4 else nodes[10]['m_Transform'][:3]
            tangent=[y-x for x,y in zip(a,b)]
            # Existing side rail is native -Y. Cross(tangent, side) is normal
            # to both, even where the tail curves steeply in the X/Z plane.
            normal=[tangent[2],0.,-tangent[0]]
            size=math.sqrt(sum(v*v for v in normal));assert size>1e-6
            transform=nodes[2*joint]['m_Transform'].copy()
            transform[:3]=[x+v*rail/size for x,v in zip(a,normal)]
            volume_indices.append(len(nodes))
            nodes.append({'m_Name':f'iv_guard_tail_volume_{joint}','m_Transform':transform,
                'm_bVirtual':True,'m_bSimulated':joint>0,'m_bFreeRotation':False,'m_nParent':-1,'m_flMass':2.,
                'm_Integrator':{'flPointDamping':1.5,'flAnimationForceAttraction':0.,'flAnimationVertexAttraction':.015,'flGravity':459.}})
            for end in (2*joint,2*joint+1):
                distance=math.dist(transform[:3],nodes[end]['m_Transform'][:3]);rod(len(nodes)-1,end,distance,distance)
        for joint in range(4):
            a,b=volume_indices[joint:joint+2]
            distance=math.dist(nodes[a]['m_Transform'][:3],nodes[b]['m_Transform'][:3]);rod(a,b,distance,distance)
            # Cross braces bound torsion; do not lock the tail into its rest pose.
            for x,y in ((a,2*joint+2),(a,2*joint+3),(b,2*joint),(b,2*joint+1)):
                distance=math.dist(nodes[x]['m_Transform'][:3],nodes[y]['m_Transform'][:3]);rod(x,y,distance*.93,distance*1.07)
        # Limit accumulated extension as well as individual segment extension.
        for joint in range(2,5):
            reach=sum(config['tail_segment_lengths_m'][:joint])*39.37007874
            rod(0,2*joint,0.,reach)
    config['physics_guard_counts']={'body':len(body_guard_indices),'tail_midpoints':len(tail_mid_indices),'body_exclusion_pairs':len(protected)*len(body_guard_indices)}
    config['physics_guard_counts']['volume_stations']=len(volume_indices)
    (ROOT/'config/runtime_dragon_drag.json').write_text(json.dumps(config,indent=2))
    result={'_class':'ImportedCloth','name':'Tide_reference_dragon_drag',
            'fx':{'m_Nodes':nodes,'m_Rods':rods},'bone_attrs':{},'rod_attrs':{}}
    (ROOT/'reports/dragon_drag_physics_source.json').write_text(json.dumps(result,indent=2))
    return result

