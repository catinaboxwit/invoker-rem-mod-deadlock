"""Quieter sleeves, a shirt-derived full waist wrap and direct outer-cape panels."""
import copy,json,re,shutil,math
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm
from cloth_pose46 import Gltf
from surface_match47 import match

old=json.loads((ROOT/'config/runtime_v47_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.48-quiet-sleeves-shirt-wrap-cape',base='staging/v47_compiled',payload='staging/v48_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_garments48'),game=str(sdk/'game/citadel_addons/invoker_rem_garments48'),hero_dmx='models/invoker_rem/garments48/body_wrap.dmx');source=Path(old['content']);content=Path(p['content']);content.mkdir(parents=True,exist_ok=True);text=(source/p['hero_model']).read_text();doc=parse_kv3(text)
for node in walk(doc):
    for value in node.values():
        if isinstance(value,str) and len(value)<240 and (source/value).is_file():
            target=content/value;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,target)
g=Gltf(ROOT/'assets/compiled_review/v47_garment_fit.gltf');bodypart=next(q for q in g.primitives if q['material']=='invoker_kid_body');cape=next(q for q in g.primitives if q['material']=='invoker_kid_cape');vpos=bodypart['positions'];uv=bodypart['uv'];names=np.array([g.nodes[n].get('name','') for n in bodypart['joints']]);torso_names=['pelvis','spine_0','spine_1','spine_2','spine_3'];torso_weight=np.sum(bodypart['weights']*np.isin(names[bodypart['ids']],torso_names),axis=1);u=uv[:,0]%1
brown=(u>.065)&(u<.61)&(uv[:,1]>.395)&(uv[:,1]<.485)&(vpos[:,1]>.43)&(vpos[:,1]<.61)
blue=(u<.63)&(uv[:,1]>=.485)&(uv[:,1]<.785)&(vpos[:,1]>.25)&(vpos[:,1]<.57)&(abs(vpos[:,0])<.32)&(torso_weight>.70)
wrapids=np.flatnonzero(brown|blue);wraptree=cKDTree(vpos[wrapids]);donor=(u<.64)&(uv[:,1]<.395)&(vpos[:,1]>.53)&(vpos[:,1]<.72)&(abs(vpos[:,0])<.33)&(torso_weight>.99);donorids=np.flatnonzero(donor);assert len(donorids)>50
center=-.110;theta=np.arctan2(vpos[donorids,0],vpos[donorids,2]-center);radius=np.linalg.norm(vpos[donorids][:,[0,2]]-[0,center],axis=1)
g46=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');cape46=next(q for q in g46.primitives if q['material']=='invoker_kid_cape');mapping=match(cape46,cape);components=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text());accessoryids=mapping[np.array(sum((components[i]['ids'] for i in (6,9,10)),[]))];accessorytree=cKDTree(cape['positions'][accessoryids]);body=dm.load(str(source/old['hero_dmx']));model=next(e for e in body.elements if e.type=='DmeModel');joints=[j.name for j in model['jointList']];jindex={n:i for i,n in enumerate(joints)};changes=[]
for mesh in [e for e in body.elements if e.type=='DmeMesh']:
    if mesh.name not in ('Invoker_Body','Invoker_Shoulder'):continue
    v=mesh['currentState'];points=np.array(v['position$0']);gp=points[:,[0,2,1]]*.0254;gp[:,2]*=-1;ids=np.array(v['blendindices$0']).reshape(-1,v['jointCount']);weights=np.array(v['blendweights$0']).reshape(-1,v['jointCount']);count=0;shiftmax=0
    for i,point in enumerate(gp):
        distance,k=(wraptree if mesh.name=='Invoker_Body' else accessorytree).query(point)
        if distance>2e-5:continue
        is_brown=mesh.name=='Invoker_Body' and brown[wrapids[k]];couple=1. if is_brown else float(np.clip((point[1]-.29)/.18,0,1));couple=couple*couple*(3-2*couple)
        if couple<1e-5:continue
        angle=math.atan2(point[0],point[2]-center);da=np.arctan2(np.sin(theta-angle),np.cos(theta-angle));height=float(np.clip(point[1],.55,.64));score=(da*.18)**2+((vpos[donorids,1]-height)*.8)**2;nearest=np.argsort(score)[:8];donor_points=donorids[nearest];mix=1/np.maximum(score[nearest],.0001);mix/=mix.sum();target_radius=float(np.average(radius[nearest],weights=mix))+.009;radial=np.array([point[0],0.,point[2]-center]);current_radius=np.linalg.norm(radial);radial/=max(current_radius,1e-8);delta=float(np.clip(target_radius-current_radius,-.008,.050))*couple;updated=point+radial*delta;points[i]=[updated[0]/.0254,-updated[2]/.0254,updated[1]/.0254]
        surface={}
        for j,wj in zip(donor_points,mix):
            for bone,w in zip(bodypart['ids'][j],bodypart['weights'][j]):
                name=names[bone]
                if name in torso_names:surface[name]=surface.get(name,0.)+float(w)*float(wj)
        total=sum(surface.values());surface={n:w/total for n,w in surface.items()};original={joints[j]:float(w) for j,w in zip(ids[i],weights[i]) if w>1e-7};blend=.98*couple;row={n:(1-blend)*original.get(n,0)+blend*surface.get(n,0) for n in set(original)|set(surface)};row=sorted(row.items(),key=lambda p:-p[1])[:4];total=sum(w for n,w in row);ids[i]=[jindex[n] for n,w in row]+[0]*(4-len(row));weights[i]=[w/total for n,w in row]+[0.]*(4-len(row));count+=1;shiftmax=max(shiftmax,abs(delta))
    v['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in points],dm.Vector3);v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(weights.flatten().tolist(),float);changes.append({'mesh':mesh.name,'edited_vertices':count,'max_rest_radial_shift_m':shiftmax})
dest=content/p['hero_dmx'];dest.parent.mkdir(parents=True,exist_ok=True);body.write(str(dest),'binary',9);nodes=doc['rootNode']['children'];next(n for n in nodes if n['_class']=='RenderMeshList')['children'][0]['filename']=p['hero_dmx'];soft=next(n for n in nodes if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children'];outer_columns=(0,1,3,4);allpoints={}
# Use native compiled bind points, in Source units, for bracing lengths.
sk=json.loads((ROOT/'reports/v47_model.json').read_text())['m_modelSkeleton'];world=[]
from scipy.spatial.transform import Rotation as R
for i,name in enumerate(sk['m_boneName']):
    m=np.eye(4);m[:3,:3]=R.from_quat(sk['m_boneRotParent'][i]).as_matrix();m[:3,3]=sk['m_bonePosParent'][i];par=sk['m_nParent'][i];world.append(world[par]@m if par>=0 else m);allpoints[name]=world[-1][:3,3]
for node in walk(soft):
    if node.get('_class')=='ClothChain':
        sleeve=node.get('name','').startswith('persona_sleeve_');outer=node.get('name') in [f'cape_{i}' for i in outer_columns]
        for index,row in enumerate(node['chain']['joints']):
            if sleeve and index>0:row['stray_radius']*=.5;row['drag']=7./30
            if outer:
                row.update(extrude_sides=0,extrude_radius=0.,end_effector=0.,twist_relax=.25,torsion_spring=0.,allow_rotation=index>0,stretch_spring=1.,bend_spring=.50,goal_strength=[1.,.42,.34,.28][index],mass=2.5 if index else 1.)
        if sleeve:node['chain']['attrs']['drag']={'display':'Extra Drag','show':True,'default':7./30}
    if node.get('_class')=='ClothNode' and node.get('cloth_node_root_bone','').startswith('iv_cloth_sleeve_') and node.get('name','').startswith('cuff_panel_frame_'):
        bone=node['cloth_node_root_bone'];source_chain=next(n for n in cloth if n.get('_class')=='ClothChain' and any(r['joint_name']==bone for r in n['chain']['joints']));row=next(r for r in source_chain['chain']['joints'] if r['joint_name']==bone);node.update(super_damping=7./30,has_stray_radius=True,stray_radius=row['stray_radius'])
# Remove obsolete rotation helpers for the four rebuilt outer columns.
cloth[:]=[n for n in cloth if not (n.get('_class')=='ClothNode' and any(n.get('cloth_node_root_bone','').startswith(f'iv_cloth_cape_{col}_') for col in outer_columns))]
springs=[];frames=[]
def spring(label,a,b,lo=.94,hi=1.04,stiffness=1.):
    length=float(np.linalg.norm(allpoints[a]-allpoints[b]));springs.append({'_class':'ClothSpring','name':label,'cloth_node_0':a,'cloth_node_1':b,'stiffness':stiffness,'enable_advanced_parameters':True,'is_length_explicit':True,'min_length':length*lo,'max_length':length*hi})
for side,cols in [('left',(0,1)),('right',(4,3))]:
    for level in (1,2,3):spring(f'cape48_{side}_width_{level}',f'iv_cloth_cape_{cols[0]}_{level}',f'iv_cloth_cape_{cols[1]}_{level}',.95,1.04)
    for col,opposite in (cols,cols[::-1]):
        for level in range(3):
            spring(f'cape48_{side}_{col}_edge_{level}',f'iv_cloth_cape_{col}_{level}',f'iv_cloth_cape_{col}_{level+1}',.95,1.03)
            spring(f'cape48_{side}_{col}_diagonal_{level}',f'iv_cloth_cape_{col}_{level}',f'iv_cloth_cape_{opposite}_{level+1}',.88,1.05,.9)
        for level in (1,2,3):
            bone=f'iv_cloth_cape_{col}_{level}';neighbor=f'iv_cloth_cape_{col}_{level+1 if level<3 else level-1}';across=f'iv_cloth_cape_{opposite}_{level}';frames.append({'_class':'ClothNode','name':'cape48_direct_'+bone,'cloth_node_root_bone':bone,'origin':[0.,0.,0.],'angles':[0.,0.,0.],'transform_alignment':3,'node_base_x0':bone,'node_base_x1':neighbor,'node_base_y0':bone,'node_base_y1':across,'allow_rotation':True,'is_static_node':False,'goal_strength':[1.,.42,.34,.28][level],'goal_damping':0.,'super_damping':.18,'gravity_z':1.,'mass':2.5,'collision_radius':.45,'has_stray_radius':True,'stray_radius':[0,2.,3.,4.][level],'cloth_collision_layer0':False,'cloth_collision_layer1':True,'cloth_collision_layer2':False,'cloth_collision_layer3':False})
cloth.extend(frames);soft['children'].extend(springs);cloth.append({'_class':'ClothShapeBox','name':'cape48_central_torso_keepout','parent_bone':'spine_0','origin':[2.5,0.,0.],'angles':[0.,0.,0.],'dimensions':[16.,10.,13.],'cloth_collision_layer0':False,'cloth_collision_layer1':True,'cloth_collision_layer2':False,'cloth_collision_layer3':False,'inverted_collision':False,'planarize':False,'bounciness':0.})
raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);out=content/p['hero_model'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v48_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v48_garments.json').write_text(json.dumps({'surface_changes':changes,'brown_vertices':int(brown.sum()),'wide_blue_vertices':int(blue.sum()),'shirt_surface_donors':len(donorids),'sleeve_movement_limit_multiplier':.5,'sleeve_point_damping_target_per_second':7.,'sleeve_mass_and_gravity_preserved':True,'outer_cape_columns':outer_columns,'direct_frames':frames,'braces':springs,'new_cape_box':cloth[-1]},indent=2));print('AUTHORED',changes,'direct cape frames',len(frames),'braces',len(springs))
