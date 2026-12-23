"""Give the visible outer cape a native cloth surface, not offset bone rails."""
import json,copy,re
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize
from v23_native import dm
from cloth_pose46 import Gltf
from surface_match47 import match
p=json.loads((ROOT/'config/runtime_v49_plan.json').read_text());content=Path(p['content']);g=Gltf(ROOT/'assets/compiled_review/v49_garments.gltf');ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');cape=next(q for q in g.primitives if q['material']=='invoker_kid_cape');old=next(q for q in ref.primitives if q['material']==cape['material']);m=match(old,cape);components=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());outerids=m[np.r_[components[3]['ids'],components[4]['ids']]];tree=cKDTree(cape['positions'][outerids]);d=dm.load(str(content/p['hero_dmx']));model=next(e for e in d.elements if e.type=='DmeModel');mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Cape');v=mesh['currentState'];positions=np.array(v['position$0']);gp=positions[:,[0,2,1]]*.0254;gp[:,2]*=-1;selected=tree.query(gp)[0]<2e-5;pi=np.array(v['position$0Indices']);saved=[]
for fs in mesh['faceSets']:
    tri=[];keep=[]
    for corner in fs['faces']:
        if corner<0:
            if tri and all(selected[pi[c]] for c in tri):keep.extend(tri+[-1])
            tri=[]
        else:tri.append(int(corner))
    fs['faces']=dm.make_array(keep,int);saved.extend(keep)
assert len(saved)>500
def trim(node):
    if 'children' not in node:return
    children=[]
    for c in node['children']:
        if c.get('shape') is not None and c['shape'].type=='DmeMesh' and c['shape']!=mesh:continue
        trim(c);children.append(c)
    node['children']=dm.make_array(children,dm.Element)
trim(model)
paint={
    'cloth_enable$0':np.where(gp[:,1]>.735,0.,1.),
    'cloth_goal_strength_v2$0':np.full(len(gp),.10),
    'cloth_goal_damping$0':np.full(len(gp),.2),
    'cloth_drag$0':np.full(len(gp),.4),
    'cloth_gravity$0':np.ones(len(gp)),
    'cloth_mass$0':np.full(len(gp),2.),
    'cloth_collision_radius$0':np.full(len(gp),.45),
    'cloth_ground_collision$0':np.zeros(len(gp)),
    'cloth_bend_stiffness$0':np.full(len(gp),.65),
    'cloth_stray_radius$0':np.full(len(gp),12.),
    'cloth_collision_layer_0$0':np.zeros(len(gp)),
    'cloth_collision_layer_1$0':np.ones(len(gp)),
    'cloth_collision_layer_2$0':np.zeros(len(gp)),
    'cloth_collision_layer_3$0':np.zeros(len(gp)),
}
for name,values in paint.items():
    v['vertexFormat'].append(name);v[name]=dm.make_array(values.tolist(),float);v[name+'Indices']=dm.make_array(pi.tolist(),int)
proxy='models/invoker_rem/surface49/outer_cape_proxy.dmx';d.write(str(content/proxy),'binary',9)
text=(content/p['hero_model']).read_text();doc=parse_kv3(text);children=doc['rootNode']['children'];node={'_class':'ClothProxyMeshFile','name':'outer_cape_surface49','filename':proxy,'import_scale':1.,'back_solve_joints':True,'back_solve_joints_drive_meshes':True,'add_bones_to_render_mesh':True,'flex_cloth_borders':False,'back_solve_influence_threshold':.05,'cloth_friction_bias':0.,'cloth_friction_scale':1.,'cloth_goal_strength_bias':0.,'cloth_goal_strength_scale':1.,'lock_goal_strength_0':False,'lock_goal_strength_1':False,'import_filter':{'exclude_by_default':False,'exception_list':[]}}
for key in ('drag','mass','gravity','collision_radius','ground_collision','ground_friction','use_rods','make_rods','anchor_free_rotate','volumetric','suspenders','bend_stiffness','stray_radius_inv','stray_radius','stray_radius_stretchiness'):node['cloth_'+key+'_scale']=1.
children.append({'_class':'ClothProxyMeshList','children':[node]});raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(content/p['hero_model']).write_text(raw);(ROOT/'reports/v49_proxy_author.json').write_text(json.dumps({'proxy_file':proxy,'source_selected_positions':int(selected.sum()),'proxy_triangles':len(saved)//4,'fixed_source_positions':int(np.sum(selected&(gp[:,1]>.735))),'cloth_proxy_streams':list(paint),'back_solve_existing_body_joints':False,'adds_surface_render_bones':True},indent=2));print('AUTHORED cape proxy',len(saved)//4,'faces;',int(selected.sum()),'surface positions')
