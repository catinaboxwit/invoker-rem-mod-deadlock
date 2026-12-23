"""A native per-surface-point cape rig, with every render point collision driven."""
import json,re,math
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize
from v23_native import dm,hierarchy,worlds
from cloth_pose46 import Gltf
from surface_match47 import match
p=json.loads((ROOT/'config/runtime_v49_plan.json').read_text());content=Path(p['content']);g=Gltf(ROOT/'assets/compiled_review/v48_garments.gltf');ref=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');cape=next(q for q in g.primitives if q['material']=='invoker_kid_cape');old=next(q for q in ref.primitives if q['material']==cape['material']);mapping=match(old,cape);components=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());outerids=mapping[np.r_[components[3]['ids'],components[4]['ids']]];tree=cKDTree(cape['positions'][outerids]);d=dm.load(str(content/p['hero_dmx']));d.allow_random_ids=True;model=next(e for e in d.elements if e.type=='DmeModel');mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name=='Invoker_Cape');v=mesh['currentState'];positions=np.array(v['position$0']);gp=positions[:,[0,2,1]]*.0254;gp[:,2]*=-1;selected=np.flatnonzero(tree.query(gp)[0]<2e-5);assert len(selected)==432
# Both faces of the fabric and coincident UV seams share a simulated center;
# the original render surface offsets preserve the material's thickness.
parent=list(range(len(selected)))
def find(i):
    while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
    return i
for a,b in cKDTree(gp[selected]).query_pairs(.002):parent[find(b)]=find(a)
groups={}
for i,pid in enumerate(selected):groups.setdefault(find(i),[]).append(int(pid))
groups=list(groups.values());centers=np.array([np.mean(positions[ids],axis=0) for ids in groups]);point_to_group={i:j for j,ids in enumerate(groups) for i in ids};joints,parents=hierarchy(model);
from v23_native import transform
base={t.name:transform(t) for t in model['baseStates'][0]['transforms']};bind={n:base.get(n,transform(j['transform'])) for n,j in joints.items()};world=worlds(joints,parents,bind);anchor=joints['spine_3'];anchorworld=world['spine_3'];meshdag=next(e for e in d.elements if e.type=='DmeDag' and e.get('shape')==mesh);centers=(transform(meshdag['transform'])@np.c_[centers,np.ones(len(centers))].T).T[:,:3]
initial=centers.copy()
frame_name='iv_cape_frame49';ft=d.add_element(frame_name,'DmeTransform');ft['position']=dm.Vector3([0.,0.,0.]);ft['orientation']=dm.Quaternion([0.,0.,0.,1.]);fj=d.add_element(frame_name,'DmeJoint');fj['transform']=ft;fj['children']=dm.make_array([],dm.Element);anchor['children'].append(fj);model['jointList'].append(fj)
for state in model['baseStates']:
    bt=d.add_element(frame_name,'DmeTransform');bt['position']=dm.Vector3([0.,0.,0.]);bt['orientation']=dm.Quaternion([0.,0.,0.,1.]);state['transforms'].append(bt)
anchor=fj
names=[];indices=[]
for i,point in enumerate(centers):
    name=f'iv_cape_surface49_{i:03d}';t=d.add_element(name,'DmeTransform');local=np.linalg.inv(anchorworld)@np.r_[point,1.];t['position']=dm.Vector3(local[:3].tolist());t['orientation']=dm.Quaternion([0.,0.,0.,1.]);joint=d.add_element(name,'DmeJoint');joint['transform']=t;joint['children']=dm.make_array([],dm.Element);anchor['children'].append(joint);indices.append(len(model['jointList']));model['jointList'].append(joint)
    for state in model['baseStates']:
        base=d.add_element(name,'DmeTransform');base['position']=dm.Vector3(local[:3].tolist());base['orientation']=dm.Quaternion([0.,0.,0.,1.]);state['transforms'].append(base)
    names.append(name)
ids=np.array(v['blendindices$0']).reshape(-1,4);weights=np.array(v['blendweights$0']).reshape(-1,4)
for pid,i in point_to_group.items():ids[pid]=[indices[i],0,0,0];weights[pid]=[1.,0.,0.,0.]
v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(weights.flatten().tolist(),float);d.write(str(content/p['hero_dmx']),'binary',9)
pi=np.array(v['position$0Indices']);edges=set();triangles=[]
for fs in mesh['faceSets']:
    face=[]
    for corner in fs['faces']:
        if corner<0:
            if face and all(pi[c] in point_to_group for c in face):
                tri=[point_to_group[int(pi[c])] for c in face]
                if len(set(tri))==3:
                    triangles.append(tuple(tri))
                    for a,b in zip(tri,tri[1:]+tri[:1]):edges.add(tuple(sorted((a,b))))
            face=[]
        else:face.append(int(corner))
neighbors={i:set() for i in range(len(groups))}
for a,b in edges:neighbors[a].add(b);neighbors[b].add(a)
text=(content/p['hero_model']).read_text();doc=parse_kv3(text);root=doc['rootNode']['children'];soft=next(n for n in root if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children'];newnodes=[];fixed=[]
for i,point in enumerate(centers):
    height=float(point[2]*.0254);static=height>.735;upper=height>.65;fixed.append(static);near=list(neighbors[i]);assert len(near)>=2
    best=max(((a,b) for a in near for b in near if a!=b),key=lambda pair:np.linalg.norm(np.cross(centers[pair[0]]-point,centers[pair[1]]-point)));a,b=best
    node={'_class':'ClothNode','name':names[i],'cloth_node_root_bone':names[i],'origin':[0.,0.,0.],'angles':[0.,0.,0.],'is_static_node':static,'allow_rotation':not static,'transform_alignment':0 if static else 4,'node_base_x0':names[i],'node_base_x1':names[a],'node_base_y0':names[i],'node_base_y1':names[b],'gravity_z':1.,'goal_strength':1. if static else (.6 if upper else .12),'goal_damping':0.,'super_damping':.3,'mass':2.5,'collision_radius':.5,'has_stray_radius':not static,'stray_radius':1.5 if upper else 12.,'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':not upper,'cloth_collision_layer3':False};cloth.append(node);newnodes.append(node)
springs=[]
def spring(a,b,lo,hi,label):
    
    if fixed[a] and fixed[b]:return
    length=float(np.linalg.norm(centers[a]-centers[b]));springs.append({'_class':'ClothSpring','name':f'cape_surface49_{label}_{a}_{b}','cloth_node_0':names[a],'cloth_node_1':names[b],'stiffness':1.,'enable_advanced_parameters':True,'is_length_explicit':True,'min_length':length*lo,'max_length':length*hi})
for a,b in sorted(edges):spring(a,b,.98,1.02,'edge')
# Opposite vertices of neighboring triangles brace bending without making
# the cape rigid; preserve the rest crease and permit 15% contraction.
edgefaces={}
for tri in set(tuple(sorted(t)) for t in triangles):
    for a,b,c in ((tri[0],tri[1],tri[2]),(tri[1],tri[2],tri[0]),(tri[2],tri[0],tri[1])):edgefaces.setdefault(tuple(sorted((a,b))),set()).add(c)
bends=set()
for opposite in edgefaces.values():
    if len(opposite)==2:
        a,b=sorted(opposite)
        if (a,b) not in edges:bends.add((a,b))
for a,b in sorted(bends):spring(a,b,.85,1.10,'bend')
from garment_frames47 import bind_world,native_pose_bank
from scipy.spatial.transform import Rotation as R
from v23_native import euler
native=json.loads((ROOT/'reports/v48_model.json').read_text())['m_modelSkeleton'];idle=native_pose_bank(g,native,g.worlds('weapon_stand_idle',0));nr=native['m_boneName'].index('root_motion');ns=native['m_boneName'].index('spine_3');target=R.from_matrix(idle[nr,:3,:3]).inv()*R.from_matrix(bind_world(native)[ns,:3,:3]);constraint={'_class':'AnimConstraintOrient','name':'cape_neutral_frame49','children':[{'_class':'AnimConstraintSlave','parent_bone':frame_name,'weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'root_motion','weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':euler(target.as_quat())}]};next(n for n in root if n['_class']=='AnimConstraintList')['children'].append(constraint);(ROOT/'config/v49_cape_frame.json').write_text(json.dumps({'frames':[{'bone':frame_name,'weight':1.,'target_quaternion':target.as_quat().tolist()}],'reference':'Actual runtime idle root basis; desired world orientation equals original bind spine frame'},indent=2))
soft['children'].extend(springs)
from runtime_common import walk
for n in walk(soft):
    if n.get('_class')=='ClothChain' and not n.get('name','').startswith('cape_'):
        for row in n['chain']['joints']:row['collision_layer_2']=False
        if 'collision_layer_2' in n['chain']['attrs']:n['chain']['attrs']['collision_layer_2']['default']=False
    if n.get('_class')=='ClothNode' and not n.get('cloth_node_root_bone','').startswith(('iv_cloth_cape_','iv_cape_surface49_')):n['cloth_collision_layer2']=False
cloth.append({'_class':'ClothShapeCapsule','name':'cape_surface49_torso_guard','parent_bone':'spine_0','point0':[-2.5,0.,0.],'point1':[7.607237,-.465531,0.],'radius0':8.2,'radius1':8.2,'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':True,'cloth_collision_layer3':False,'inverted_collision':False,'planarize':False,'bounciness':0.})
cloth.append({'_class':'ClothShapeBox','name':'cape_surface49_torso_box','parent_bone':'spine_0','origin':[2.5,0.,0.],'angles':[0.,0.,0.],'dimensions':[16.,16.,18.],'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':True,'cloth_collision_layer3':False,'inverted_collision':False,'planarize':False,'bounciness':0.})
native=json.loads((ROOT/'reports/v48_model.json').read_text())['m_modelSkeleton']
for name,bone,end,r0,r1 in [('hip','pelvis',[0.,0.,.01],8.5,8.5),('thighL','leg_upper_L',np.array(native['m_bonePosParent'][native['m_boneName'].index('leg_lower_L')])*.75,5.4,4.5),('thighR','leg_upper_R',np.array(native['m_bonePosParent'][native['m_boneName'].index('leg_lower_R')])*.75,5.4,4.5)]:
    cloth.append({'_class':'ClothShapeCapsule','name':'cape_surface49_'+name+'_guard','parent_bone':bone,'point0':[0.,0.,0.],'point1':list(map(float,end)),'radius0':r0,'radius1':r1,'cloth_collision_layer0':False,'cloth_collision_layer1':False,'cloth_collision_layer2':True,'cloth_collision_layer3':False,'inverted_collision':False,'planarize':False,'bounciness':0.})
raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(content/p['hero_model']).write_text(raw);report={'surface_bones':names,'surface_centers_source':centers.tolist(),'fixed_nodes':int(sum(fixed)),'dynamic_nodes':int(len(fixed)-sum(fixed)),'maximum_bind_surface_clearance_shift_m':float(np.linalg.norm(centers-initial,axis=1).max()*.0254),'source_render_positions':len(selected),'edge_rods':len(edges),'bend_rods':len(bends),'proxy_import_used':False,'all_new_bones_parent':frame_name,'new_nodes':newnodes};(ROOT/'config/v49_cape_surface.json').write_text(json.dumps(report,indent=2));print('AUTHORED',len(groups),'cape surface bones;',len(edges),'edges;',len(bends),'bend links; fixed',sum(fixed))
