"""Right-cuff gravity frame, surface belt fit and free outer cape panels."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm,euler
from cloth_pose46 import Gltf
from garment_frames47 import native_pose_bank

old=json.loads((ROOT/'config/runtime_v46_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.47-cuff-belt-cape-fit',base='staging/v46_compiled',payload='staging/v47_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_fit47'),game=str(sdk/'game/citadel_addons/invoker_rem_fit47'),hero_dmx='models/invoker_rem/fit47/body_fit.dmx');source=Path(old['content']);content=Path(p['content']);content.mkdir(parents=True,exist_ok=True);text=(source/p['hero_model']).read_text();doc=parse_kv3(text)
for node in walk(doc):
    for value in node.values():
        if isinstance(value,str) and len(value)<240 and (source/value).is_file():
            dest=content/value;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,dest)
g=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');bodypart=next(q for q in g.primitives if q['material']=='invoker_kid_body');capepart=next(q for q in g.primitives if q['material']=='invoker_kid_cape');components=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());outerids=np.array(components[3]['ids']+components[4]['ids']);outertree=cKDTree(capepart['positions'][outerids]);buckleids=np.array(components[6]['ids']);buckletree=cKDTree(capepart['positions'][buckleids]);outerlow=float(capepart['positions'][outerids,1].min());outerhigh=float(capepart['positions'][outerids,1].max())
uv=bodypart['uv'];pos=bodypart['positions'];belt=(uv[:,0]%1>.065)&(uv[:,0]%1<.61)&(uv[:,1]>.395)&(uv[:,1]<.485)&(pos[:,1]>.43)&(pos[:,1]<.61);beltids=np.flatnonzero(belt);belttree=cKDTree(pos[beltids]);torso=np.array([g.nodes[n].get('name','') for n in bodypart['joints']]);shirt=~belt&(pos[:,1]>.40)&(pos[:,1]<.64)&(abs(pos[:,0])<.23)&(pos[:,2]<.09)&(np.sum(bodypart['weights']*np.isin(torso[bodypart['ids']],['pelvis','spine_0','spine_1','spine_2','spine_3']),axis=1)>.95);shirtids=np.flatnonzero(shirt);shirttree=cKDTree(pos[shirtids]);shirt_theta=np.arctan2(pos[shirtids,0],pos[shirtids,2]+.110);shirt_radii=np.linalg.norm(pos[shirtids][:,[0,2]]+[0.,.110],axis=1);body=dm.load(str(source/old['hero_dmx']));model=next(e for e in body.elements if e.type=='DmeModel');joints=[j.name for j in model['jointList']];jindex={n:i for i,n in enumerate(joints)};changes=[]
for mesh in [e for e in body.elements if e.type=='DmeMesh']:
    if mesh.name not in ('Invoker_Body','Invoker_Cape','Invoker_Shoulder'):continue
    v=mesh['currentState'];points=np.array(v['position$0']);gpoints=points[:,[0,2,1]]*.0254;gpoints[:,2]*=-1;weights=np.array(v['blendweights$0']).reshape(-1,v['jointCount']);ids=np.array(v['blendindices$0']).reshape(-1,v['jointCount']);edited=0;maxshift=0.
    for i,point in enumerate(gpoints):
        row={joints[j]:float(w) for j,w in zip(ids[i],weights[i]) if w>1e-7};shift=np.zeros(3)
        if mesh.name in ('Invoker_Body','Invoker_Shoulder'):
            distance,k=(belttree if mesh.name=='Invoker_Body' else buckletree).query(point)
            if distance>2e-5:continue
            radial=np.array([point[0],0.,point[2]+.110]);radial/=max(np.linalg.norm(radial),1e-8)
            theta=np.arctan2(point[0],point[2]+.110);delta=np.arctan2(np.sin(shirt_theta-theta),np.cos(shirt_theta-theta));near_angle=(abs(delta)<.35)&(abs(pos[shirtids,1]-point[1])<.07);radius=float(np.linalg.norm(point[[0,2]]+[0.,.110]));target=float(np.quantile(shirt_radii[near_angle],.80))+.003 if near_angle.any() else radius+.006;amount=float(np.clip(target-radius,.003,.025))
            shift=radial*amount
            # Match the adjacent shirt's skeletal field; remove leg-driven tug
            # from the band while keeping its current waist placement.
            _,near=shirttree.query(point,k=12);qids=shirtids[near];d=np.linalg.norm(pos[qids]-point,axis=1);w=1/np.maximum(d,.005)**2;w/=w.sum();surface={}
            for qi,mix in zip(qids,w):
                for j,value in zip(bodypart['ids'][qi],bodypart['weights'][qi]):
                    name=torso[j]
                    if name in ('pelvis','spine_0','spine_1','spine_2','spine_3'):surface[name]=surface.get(name,0.)+float(value)*float(mix)
            norm=sum(surface.values());assert norm>.7;surface={n:value/norm for n,value in surface.items()};kept={n:value for n,value in row.items() if n in ('pelvis','spine_0','spine_1','spine_2','spine_3')};norm=sum(kept.values());assert norm>.7;kept={n:value/norm for n,value in kept.items()};blend=.75 if mesh.name=='Invoker_Body' else .85;row={n:(1-blend)*kept.get(n,0)+blend*surface.get(n,0) for n in set(kept)|set(surface)}
        else:
            distance,k=outertree.query(point)
            if distance>2e-5:continue
            t=np.clip((outerhigh-point[1])/(outerhigh-outerlow),0,1);u=np.clip((t-.15)/.60,0,1);free=u*u*(3-2*u);anchored={n:value for n,value in row.items() if not n.startswith('iv_cloth_cape_')};cloth={n:value for n,value in row.items() if n.startswith('iv_cloth_cape_')};ct=sum(cloth.values())
            if ct>.01:
                released=sum(anchored.values())*free;row={n:value*(1-free) for n,value in anchored.items()};row.update({n:value+released*value/ct for n,value in cloth.items()})
            curl=np.clip((t-.50)/.50,0,1);curl=curl*curl*(3-2*curl);shift=np.array([np.sign(point[0])*.010*curl,.015*curl,-.008*curl])
        if np.linalg.norm(shift)<1e-8 and mesh.name!='Invoker_Cape':continue
        updated=sorted(((n,w) for n,w in row.items() if w>1e-7),key=lambda x:-x[1])[:4];total=sum(w for n,w in updated);ids[i]=[jindex[n] for n,w in updated]+[0]*(4-len(updated));weights[i]=[w/total for n,w in updated]+[0.]*(4-len(updated));target=point+shift;points[i]=np.array([target[0],-target[2],target[1]])/.0254;maxshift=max(maxshift,float(np.linalg.norm(shift)));edited+=1
    v['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in points],dm.Vector3);v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(weights.flatten().tolist(),float);changes.append({'mesh':mesh.name,'edited_vertices':edited,'maximum_rest_surface_shift_m':maxshift})
dest=content/p['hero_dmx'];dest.parent.mkdir(parents=True,exist_ok=True);body.write(str(dest),'binary',9);nodes=doc['rootNode']['children'];next(n for n in nodes if n['_class']=='RenderMeshList')['children'][0]['filename']=p['hero_dmx'];constraints=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];native=json.loads((ROOT/'reports/v46_model.json').read_text())['m_modelSkeleton'];names=native['m_boneName'];local=[];world=[]
for i,n in enumerate(names):
    m=np.eye(4);m[:3,:3]=R.from_quat(native['m_boneRotParent'][i]).as_matrix();m[:3,3]=native['m_bonePosParent'][i];local.append(m);par=native['m_nParent'][i];world.append(world[par]@m if par>=0 else m)
idle_pose=native_pose_bank(g,native,g.worlds('weapon_stand_idle',0));root=idle_pose[names.index('root_motion')];right=[]
for col in (0,1):
    bone=f'iv_cloth_sleeve_R_{col}_0';i=names.index(bone);end=idle_pose[names.index(f'iv_cloth_sleeve_R_{col}_2')][:3,3];direction=end-idle_pose[i][:3,3];direction/=np.linalg.norm(direction);align=R.align_vectors([[0,0,-1]],[direction])[0];goal=R.from_matrix(root[:3,:3]).inv()*align*R.from_matrix(idle_pose[i][:3,:3]);node={'_class':'AnimConstraintOrient','name':f'right_cuff_gravity_frame47_{col}','children':[{'_class':'AnimConstraintSlave','parent_bone':bone,'weight':.8,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},{'_class':'AnimConstraintBoneInput','parent_bone':'root_motion','weight':1.,'relative_origin':[0.,0.,0.],'relative_angles':euler(goal.as_quat())}]};constraints.append(node);right.append({'bone':bone,'weight':.8,'target_quaternion':goal.as_quat().tolist(),'idle_reference_tip_down_alignment':float(np.dot(align.apply(direction),[0,0,-1])),'reference_clip':'weapon_stand_idle frame 0; native bind root has a different basis'})
soft=next(n for n in nodes if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children']
for node in walk(soft):
    if node.get('_class')=='ClothChain':
        cape=node.get('name','').startswith('cape_')
        for row in node['chain']['joints']:
            for layer in range(4):row['collision_layer_'+str(layer)]=(layer==1) if cape else (layer!=1)
        for layer in range(4):node['chain']['attrs']['collision_layer_'+str(layer)]={'display':'Collision Layer '+str(layer),'show':True,'default':(layer==1) if cape else (layer!=1)}
    elif node.get('_class')=='ClothNode':
        cape=node.get('cloth_node_root_bone','').startswith('iv_cloth_cape_')
        for layer in range(4):node['cloth_collision_layer'+str(layer)]=(layer==1) if cape else (layer!=1)
cloth.append({'_class':'ClothShapeCapsule','name':'outer_cape_torso_clearance47','parent_bone':'spine_0','point0':[-2.5,0.,0.],'point1':[7.607237,-.465531,0.],'radius0':5.6,'radius1':5.6,'cloth_collision_layer0':False,'cloth_collision_layer1':True,'cloth_collision_layer2':False,'cloth_collision_layer3':False,'inverted_collision':False,'planarize':False,'bounciness':0.})
raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);out=content/p['hero_model'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v47_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v47_garment_fit.json').write_text(json.dumps({'surface_changes':changes,'right_cuff_gravity_frames':right,'left_sleeve_unchanged':True,'all_sleeve_mass_drag_gravity_and_spring_paint_unchanged':True,'outer_cape_ids':outerids.tolist(),'belt_ids':beltids.tolist(),'outer_cape_collision_layer':1,'cape_only_capsule':cloth[-1]},indent=2));print('AUTHORED',changes,'right gravity frames',len(right))
