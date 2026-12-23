"""ModelDoc cloth settings based on Source 2 Viewer's cloth source schema."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def cloth_node():
    config=json.loads((ROOT/'config/runtime_garments.json').read_text())
    children=[{'_class':'ClothParams','name':'Invoker garment cloth','default_gravity_scale':1.,
               'extra_iterations':4,'extra_goal_iterations':2,'default_vel_air_drag':2.,
               'new_style':True,'unitless_damping':True,'default_stretch':0.,'add_stiffness_rods':True}]
    for chain in config['chains']:
        rows=[]
        for i,name in enumerate(chain['bones']):
            rows.append({'joint_name':name,'joint_parent':chain['bones'][i-1] if i else '',
                         'simulate':i>0,'allow_rotation':True,'lock_translation':i==0,
                         'goal_strength':1. if i==0 else [.9,.75,.55][i-1],
                         'goal_damping':.6,'twist_relax':1.,'gravity_z':1.,'drag':.3,
                         'collision_radius':.3,'stray_radius':i*.6,'world_collision':False,
                         'stretch_spring':1.,'bend_spring':1.,'extrude_sides':0,'mass':1.})
        attrs={key:{'display':key,'show':True,'ui_order':i,'default':value}
               for i,(key,value) in enumerate(rows[0].items())}
        children.append({'_class':'ClothChain','name':chain['name'],'root_bone':chain['bones'][0],
                         'chain':{'joints':rows,'attrs':attrs,'selection':[],'version':2}})
    def capsule(name,parent,a,b,radius):
        return {'_class':'ClothShapeCapsule','name':name,'parent_bone':parent,
                'point0':a,'point1':b,'radius0':radius,'radius1':radius,
                'cloth_collision_layer0':True,'cloth_collision_layer1':True,
                'cloth_collision_layer2':True,'cloth_collision_layer3':True,
                'inverted_collision':False,'planarize':False,'bounciness':0.}
    for collider in config.get('colliders',[]):
        children.append({'_class':'ClothNode','name':'anchor_'+collider['parent'],
                         'cloth_node_root_bone':collider['parent'],'is_static_node':True})
        children.append(capsule(**collider))
    # CSDK 13 compiles these as root nodes; an enclosing Softbody folder is
    # accepted silently but drops all simulation data in this toolchain.
    return children
