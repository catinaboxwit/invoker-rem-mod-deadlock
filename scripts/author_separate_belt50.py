"""Restore the tunic and author an independent, solid leather belt accessory."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm
from cloth_pose46 import Gltf
from garment_surface49 import ray_hits,merged_weights

old=json.loads((ROOT/'config/runtime_v49_plan.json').read_text());original=json.loads((ROOT/'config/runtime_v46_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.50-separate-leather-belt',base='staging/v49_compiled',payload='staging/v50_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_belt50'),game=str(sdk/'game/citadel_addons/invoker_rem_belt50'),hero_dmx='models/invoker_rem/belt50/body_restored_shirt.dmx',belt_dmx='models/invoker_rem/belt50/separate_belt.dmx');source=Path(old['content']);content=Path(p['content']);content.mkdir(parents=True,exist_ok=True);text=(source/p['hero_model']).read_text();doc=parse_kv3(text)
for node in walk(doc):
    for value in node.values():
        if isinstance(value,str) and len(value)<240 and (source/value).is_file():
            out=content/value;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,out)
body=dm.load(str(source/old['hero_dmx']));orig=dm.load(str(Path(original['content'])/original['hero_dmx']));body.allow_random_ids=True;orig.allow_random_ids=True
def mesh(d,name):return next(e for e in d.elements if e.type=='DmeMesh' and e.name==name)
def clone_array(values):return copy.deepcopy(values)
# Restore the entire tunic and its front accessories, rather than scaling the
# blue lower shirt or deforming it to stand in for a belt.
for name in ('Invoker_Body','Invoker_Shoulder'):
    a=mesh(orig,name)['currentState'];b=mesh(body,name)['currentState']
    for key in ('position$0','blendweights$0','blendindices$0'):b[key]=clone_array(a[key])
model=next(e for e in orig.elements if e.type=='DmeModel');joints=[j.name for j in model['jointList']];jindex={n:i for i,n in enumerate(joints)};shirt=mesh(orig,'Invoker_Body');sv=shirt['currentState'];pos=np.array(sv['position$0']);gp=pos[:,[0,2,1]]*.0254;gp[:,2]*=-1;pi=np.array(sv['position$0Indices']);uv=np.array(sv['texcoord$0'])[np.array(sv['texcoord$0Indices'])];uv[:,1]=1-uv[:,1];skinids=np.array(sv['blendindices$0']).reshape(-1,4);skinweights=np.array(sv['blendweights$0']).reshape(-1,4);faces=np.array(shirt['faceSets'][0]['faces']).reshape(-1,4)[:,:3]
g=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');part=next(q for q in g.primitives if q['material']=='invoker_kid_body');component=json.loads((ROOT/'reports/v47_components_invoker_kid_body.json').read_text())[0]['ids'];main=np.zeros(len(part['positions']),bool);main[component]=True;surfacefaces=part['faces'][main[part['faces']].all(axis=1)];reference_world=g.worlds('weapon_stand_idle',0);posed_shirt=g.pose(part,reference_world);triangles=posed_shirt[surfacefaces]

def clip(poly,axis,value,above):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da=a['uv'][axis]-value;db=b['uv'][axis]-value;ia=da>=-1e-9 if above else da<=1e-9;ib=db>=-1e-9 if above else db<=1e-9
        if ia:out.append(a)
        if ia!=ib:
            t=da/(da-db);out.append({'uv':a['uv']*(1-t)+b['uv']*t,'bary':a['bary']*(1-t)+b['bary']*t,'tri':a['tri']})
    return out

# A taut, constant-width band around the convex shirt envelope. Reusing the
# painted strip's original geometry would inherit the tunic's jagged folds.
from scipy.spatial import ConvexHull
segments=64;marker=(part['uv'][:,0]%1>.066)&(part['uv'][:,0]%1<.612)&(part['uv'][:,1]>.405)&(part['uv'][:,1]<.474)&(part['positions'][:,1]>.43)&(part['positions'][:,1]<.62);height=float(np.median(posed_shirt[marker,1]));cx=float(np.mean(posed_shirt[marker,0]));cz=float(np.mean(posed_shirt[marker,2]));width=.045;sampleangles=np.linspace(0,2*np.pi,192,endpoint=False);samples=[]
for y in np.linspace(height-width/2,height+width/2,5):
    origins=np.tile([cx,y,cz],(len(sampleangles),1));dirs=np.column_stack((np.sin(sampleangles),np.zeros(len(sampleangles)),np.cos(sampleangles)));samplehits=ray_hits(origins,origins,dirs,triangles)
    for o,d,h in zip(origins,dirs,samplehits):
        if h[0] is not None:samples.append((o+d*h[0])[[0,2]])
samples=np.array(samples);hull=ConvexHull(samples);poly=samples[hull.vertices];edges2=np.roll(poly,-1,axis=0)-poly;normals2=np.column_stack((edges2[:,1],-edges2[:,0]));normals2/=np.linalg.norm(normals2,axis=1)[:,None];planes=np.sum(normals2*poly,axis=1)+.006;center2=np.array([cx,cz]);angles=np.linspace(0,2*np.pi,segments,endpoint=False);origins=np.tile([cx,height,cz],(segments,1));dirs=np.column_stack((np.sin(angles),np.zeros(segments),np.cos(angles)));centerhits=ray_hits(origins,origins,dirs,triangles);profiles=[];ringrows=[]
for i,theta in enumerate(angles):
    ray=np.array([np.sin(theta),np.cos(theta)]);den=normals2@ray;dist=np.divide(planes-normals2@center2,den,out=np.full(len(den),np.inf),where=den>1e-8);profiles.append(float(np.min(dist[dist>0])));hit,face,bary=centerhits[i]
    if face is not None:named=merged_weights(g,part,surfacefaces[face],bary)
    else:
        nearest=int(np.argmin(np.linalg.norm(part['positions'][component]-origins[i]-dirs[i]*profiles[-1],axis=1)));ids=part['ids'][component[nearest]];ws=part['weights'][component[nearest]];names=[g.nodes[j]['name'] for j in part['joints']];named={names[j]:float(w) for j,w in zip(ids,ws) if w>0}
    ringrows.append({jindex[n]:w for n,w in named.items() if n in jindex})
smoothed=[]
for i in range(segments):
    row={}
    for offset,blend in [(-1,.25),(0,.5),(1,.25)]:
        for j,w in ringrows[(i+offset)%segments].items():row[j]=row.get(j,0)+w*blend
    row=sorted(row.items(),key=lambda q:-q[1])[:4];total=sum(w for j,w in row);smoothed.append([(j,w/total) for j,w in row])
# A belt is a waist attachment, not a leg-driven cloth strip.
uniform=[(jindex['pelvis'],.4),(jindex['spine_0'],.6)];smoothed=[uniform for i in range(segments)]
bone_names=[g.nodes[n]['name'] for n in part['joints']];bone_lookup={n:i for i,n in enumerate(bone_names)}
def blend_matrix(row):
    return sum(w*(reference_world[part['joints'][bone_lookup[joints[j]]]]@part['bind'][bone_lookup[joints[j]]]) for j,w in row)
outer=[];base=[];direction=[];weights=[];hits=[];beltfaces=[];corner_uv=[];outer_world=[]
for i,theta in enumerate(angles):
    for y in (height+width/2,height-width/2):
        o=np.array([cx,y,cz]);inverse=np.linalg.inv(blend_matrix(smoothed[i]));point=o+dirs[i]*profiles[i];outer_world.append(point);outer.append((inverse@np.r_[point,1.])[:3]);base.append((inverse@np.r_[o+dirs[i]*(centerhits[i][0] if centerhits[i][0] is not None else profiles[i]-.006),1.])[:3]);direction.append(inverse[:3,:3]@dirs[i]);weights.append(smoothed[i]);hits.append(centerhits[i])
for i in range(segments):
    j=(i+1)%segments;u=lambda k:.068+(.600-.068)*(1-abs((k/(segments/2))-1));ua=u(i);ub=u(i+1);top_i=2*i;bottom_i=2*i+1;top_j=2*j;bottom_j=2*j+1
    beltfaces.extend([[top_i,bottom_i,bottom_j],[top_i,bottom_j,top_j]]);corner_uv.extend([(ua,.405),(ua,.474),(ub,.474),(ua,.405),(ub,.474),(ub,.405)])
outer=np.array(outer);base=np.array(base);direction=np.array(direction)
# Two millimetres of leather, with closed edges; no coincident overlay faces.
thickness=.002;inner=outer-direction*thickness;N=len(outer);allpoints=np.r_[outer,inner];allrows=weights+weights;allfaces=[];alluv=[]
for k,tri in enumerate(beltfaces):
    allfaces.append(tri);alluv.extend(corner_uv[k*3:k*3+3]);allfaces.append([i+N for i in tri[::-1]]);alluv.extend(corner_uv[k*3:k*3+3][::-1])
edges={}
for k,tri in enumerate(beltfaces):
    for c in range(3):
        a,b=tri[c],tri[(c+1)%3];edges.setdefault(tuple(sorted((a,b))),[]).append((a,b,np.array(corner_uv[k*3+c]),np.array(corner_uv[k*3+(c+1)%3])))
boundary=0
for rows in edges.values():
    if len(rows)!=1:continue
    a,b,ua,ub=rows[0];boundary+=1
    for tri,tex in [([a,b,b+N],[(.20,.44),(.24,.44),(.24,.45)]),([a,b+N,a+N],[(.20,.44),(.24,.45),(.20,.45)])]:allfaces.append(tri);alluv.extend(tex)

def add_mesh(name,points,rows,triangles,texcoords,material,dagtransform):
    vertex=orig.add_element('bind','DmeVertexData');vertex['vertexFormat']=dm.make_array(['position$0','texcoord$0','blendweights$0','blendindices$0','balance$0','normal$0'],str);vertex['flipVCoordinates']=True;vertex['jointCount']=4;raw=points[:,[0,2,1]]/.0254;raw[:,1]*=-1;vertex['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in raw],dm.Vector3);corners=np.array(triangles).flatten();vertex['position$0Indices']=dm.make_array(corners.tolist(),int);tex=np.array(texcoords);tex[:,1]=1-tex[:,1];vertex['texcoord$0']=dm.make_array([dm.Vector2(q.tolist()) for q in tex],dm.Vector2);vertex['texcoord$0Indices']=dm.make_array(list(range(len(corners))),int);bi=[];bw=[]
    for row in rows:
        bi.extend([j for j,w in row]+[0]*(4-len(row)));bw.extend([w for j,w in row]+[0.]*(4-len(row)))
    vertex['blendindices$0']=dm.make_array(bi,int);vertex['blendweights$0']=dm.make_array(bw,float);vertex['balance$0']=dm.make_array([.5]*len(points),float);vertex['balance$0Indices']=dm.make_array(corners.tolist(),int)
    normals=np.zeros_like(points)
    for tri in triangles:
        a,b,c=tri;n=np.cross(points[b]-points[a],points[c]-points[a]);normals[tri]+=n
    lengths=np.linalg.norm(normals,axis=1);normals/=np.maximum(lengths,1e-9)[:,None];nr=normals[corners][:,[0,2,1]];nr[:,1]*=-1;vertex['normal$0']=dm.make_array([dm.Vector3(q.tolist()) for q in nr],dm.Vector3);vertex['normal$0Indices']=dm.make_array(list(range(len(corners))),int)
    fs=orig.add_element(name+'_faces','DmeFaceSet');fs['material']=material;fs['faces']=dm.make_array([v for i in range(len(triangles)) for v in [i*3,i*3+1,i*3+2,-1]],int);obj=orig.add_element(name,'DmeMesh');obj['visible']=True;obj['bindState']=vertex;obj['currentState']=vertex;obj['baseStates']=dm.make_array([vertex],dm.Element);obj['faceSets']=dm.make_array([fs],dm.Element);obj['deltaStates']=dm.make_array([],dm.Element)
    for key in ('deltaStateWeights','deltaStateWeightsLagged'):obj[key]=dm.make_array([],dm.Vector2)
    dag=orig.add_element(name,'DmeDag');dag['transform']=dagtransform;dag['shape']=obj;dag['children']=dm.make_array([],dm.Element);return dag

bodydag=next(e for e in orig.elements if e.type=='DmeDag' and e.get('shape')==shirt);leather=add_mesh('Leather_Belt50',allpoints,allrows,allfaces,alluv,shirt['faceSets'][0]['material'],bodydag['transform'])
# Move the original gold buckle into the same independent accessory file.
shoulder=mesh(orig,'Invoker_Shoulder');v=shoulder['currentState'];sp=np.array(v['position$0']);sg=sp[:,[0,2,1]]*.0254;sg[:,2]*=-1;cape=next(q for q in g.primitives if q['material']=='invoker_kid_cape');buckleids=json.loads((ROOT/'reports/v47_components_invoker_kid_cape.json').read_text())[6]['ids'];selected=cKDTree(cape['positions'][buckleids]).query(sg)[0]<2e-5;spi=np.array(v['position$0Indices']);suv=np.array(v['texcoord$0'])[np.array(v['texcoord$0Indices'])];suv[:,1]=1-suv[:,1];sourcefaces=np.array(shoulder['faceSets'][0]['faces']).reshape(-1,4);keep=[];take=[]
for tri in sourcefaces:
    (take if selected[spi[tri[:3]]].all() else keep).extend(tri.tolist())
assert len(take)>100
mesh(body,'Invoker_Shoulder')['faceSets'][0]['faces']=dm.make_array(keep,int);tris=np.array(take).reshape(-1,4)[:,:3];used=np.unique(spi[tris]);remap={int(j):i for i,j in enumerate(used)};bp=sg[used].copy();frontrow=smoothed[0];matrix=blend_matrix(frontrow);worldplate=(matrix@np.c_[bp,np.ones(len(bp))].T).T[:,:3];worldplate[:,0]+=cx-float(np.mean(worldplate[:,0]));worldplate[:,1]+=height+width*.45-float(worldplate[:,1].max());seat=float(np.max(np.array(outer_world)[:,2]));upper=worldplate[:,1]>height-width*.2;shift=max(0.,seat+.002-float(np.quantile(worldplate[upper,2],.2)));rayorigins=worldplate.copy();rayorigins[:,2]=float(posed_shirt[component,2].min())-.1;raydirs=np.tile([0.,0.,1.],(len(bp),1));platehits=ray_hits(worldplate,rayorigins,raydirs,triangles)
for point,origin,hit in zip(worldplate,rayorigins,platehits):
    if hit[0] is not None:shift=max(shift,float(origin[2]+hit[0]+.003-point[2]))
worldplate[:,2]+=shift;bp=(np.linalg.inv(matrix)@np.c_[worldplate,np.ones(len(bp))].T).T[:,:3];brows=[frontrow]*len(bp);btris=[[remap[int(j)] for j in spi[tri]] for tri in tris];buv=suv[tris].reshape(-1,2);sdag=next(e for e in orig.elements if e.type=='DmeDag' and e.get('shape')==shoulder);buckle=add_mesh('Gold_Buckle50',bp,brows,btris,buv,shoulder['faceSets'][0]['material'],sdag['transform'])
def strip_meshes(node):
    if 'children' not in node:return
    children=[]
    for child in node['children']:
        if child.get('shape') is not None and child['shape'].type=='DmeMesh':continue
        strip_meshes(child);children.append(child)
    node['children']=dm.make_array(children,dm.Element)
strip_meshes(model)
if 'combinationOperator' in orig.root:del orig.root['combinationOperator']
model['children'].append(leather);model['children'].append(buckle)
# Import only the accessory's actual skin bones and their native ancestry.
oldjoints=list(model['jointList']);parents={c.name:j.name for j in oldjoints if j.type=='DmeJoint' for c in j.get('children',[]) if c.type=='DmeJoint'};used=set()
for dag in (leather,buckle):
    data=dag['shape']['currentState']
    for j,w in zip(data['blendindices$0'],data['blendweights$0']):
        if w>0:used.add(oldjoints[j].name)
for n in list(used):
    while n in parents:n=parents[n];used.add(n)
keep=[j for j in oldjoints if j.name in used];newindex={j.name:i for i,j in enumerate(keep)}
for state in model['baseStates']:
    byname={t.name:t for t in state['transforms']};state['transforms']=dm.make_array([byname[j.name] for j in keep],dm.Element)
for dag in (leather,buckle):
    data=dag['shape']['currentState'];data['blendindices$0']=dm.make_array([newindex[oldjoints[j].name] if w>0 else 0 for j,w in zip(data['blendindices$0'],data['blendweights$0'])],int)
for joint in oldjoints:
    if joint.type=='DmeJoint':joint['children'][:]=[c for c in joint.get('children',[]) if c.type!='DmeJoint' or c.name in used]
model['children'][:]=[c for c in model['children'] if c.type!='DmeJoint' or c.name in used];model['jointList']=dm.make_array(keep,dm.Element)

# Anchor the fabric under the belt to the same waist field. Back-bind each
# changed vertex so the actual standing tunic silhouette remains unchanged.
bodymesh=mesh(body,'Invoker_Body');bv=bodymesh['currentState'];bodypositions=np.array(bv['position$0']);bodyids=np.array(bv['blendindices$0']).reshape(-1,4);bodyweights=np.array(bv['blendweights$0']).reshape(-1,4);bodygp=bodypositions[:,[0,2,1]]*.0254;bodygp[:,2]*=-1;tree=cKDTree(part['positions'][component]);normalmap={};anchored=[]
for i,point in enumerate(bodygp):
    near=tree.query_ball_point(point,2e-5)
    if not near:continue
    oldrow={int(j):float(w) for j,w in zip(bodyids[i],bodyweights[i]) if w>0}
    def score(k):
        named=merged_weights(g,part,[k],[1.]);return sum(abs(oldrow.get(jindex[n],0)-w) for n,w in named.items() if n in jindex)
    k=min((component[j] for j in near),key=score);target=posed_shirt[k];dy=abs(float(target[1]-height));amount=float(np.clip((.12-dy)/.065,0,1));theta=abs(float(np.arctan2(target[0]-cx,target[2]-cz)));below=height-target[1]
    if 0<below<.28:amount=max(amount,float(np.clip((.28-below)/.035,0,1)))
    if amount<=1e-7:continue
    u=dict(uniform);newrow={j:(1-amount)*oldrow.get(j,0)+amount*u.get(j,0) for j in set(oldrow)|set(u)};newrow=sorted(newrow.items(),key=lambda q:-q[1])[:4];total=sum(w for j,w in newrow);newrow=[(j,w/total) for j,w in newrow if w>1e-7];newmatrix=blend_matrix(newrow);newpoint=(np.linalg.inv(newmatrix)@np.r_[target,1.])[:3];bodypositions[i]=[newpoint[0]/.0254,-newpoint[2]/.0254,newpoint[1]/.0254];bodyids[i]=[j for j,w in newrow]+[0]*(4-len(newrow));bodyweights[i]=[w for j,w in newrow]+[0.]*(4-len(newrow));oldmatrix=sum(float(w)*(reference_world[part['joints'][int(j)]]@part['bind'][int(j)]) for j,w in zip(part['ids'][k],part['weights'][k]));normalmap[i]=np.linalg.inv(newmatrix[:3,:3])@oldmatrix[:3,:3];anchored.append(i)
bv['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in bodypositions],dm.Vector3);bv['blendindices$0']=dm.make_array(bodyids.flatten().tolist(),int);bv['blendweights$0']=dm.make_array(bodyweights.flatten().tolist(),float);normals=np.array(bv['normal$0']);nindex=np.array(bv['normal$0Indices']);pindex=np.array(bv['position$0Indices']);oldnormals=normals.copy()
for corner,pid in enumerate(pindex):
    if int(pid) not in normalmap:continue
    normal=oldnormals[nindex[corner]][[0,2,1]].copy();normal[2]*=-1;normal=normalmap[int(pid)]@normal;normal/=max(np.linalg.norm(normal),1e-9);normals[nindex[corner]]=[normal[0],-normal[2],normal[1]]
bv['normal$0']=dm.make_array([dm.Vector3(q.tolist()) for q in normals],dm.Vector3)
for path in (p['hero_dmx'],p['belt_dmx']):(content/path).parent.mkdir(parents=True,exist_ok=True)
body.write(str(content/p['hero_dmx']),'binary',9);orig.write(str(content/p['belt_dmx']),'binary',9);render=next(n for n in doc['rootNode']['children'] if n['_class']=='RenderMeshList')['children'];render[0]['filename']=p['hero_dmx'];render.append({'_class':'RenderMeshFile','name':'separate_belt50','filename':p['belt_dmx']});raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);(content/p['hero_model']).write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v50_plan.json').write_text(json.dumps(p,indent=2));report={'reference_animation':'weapon_stand_idle at time 0; mesh fitted in animated space and bound back to source','reference_waist_height_m':height,'original_shirt_source_build':46,'shirt_reference_shape_preserved_without_enlargement':True,'shirt_waist_anchor_vertices':len(anchored),'waist_skin_field':{'pelvis':.4,'spine_0':.6},'separate_render_file':p['belt_dmx'],'accessory_meshes':['Leather_Belt50','Gold_Buckle50'],'leather_surface_vertices':N,'outer_triangles':len(beltfaces),'solid_triangles':len(allfaces),'boundary_edges_closed':boundary,'leather_thickness_m':thickness,'outer_clearance_m':.006,'actual_shirt_ray_hits':sum(t[0] is not None for t in hits),'max_leather_radial_shift_m':float(np.linalg.norm(outer-base,axis=1).max()),'buckle_forward_shift_m':shift,'buckle_removed_from_original_shoulder_mesh':True,'no_bones_added':True};(ROOT/'config/v50_separate_belt.json').write_text(json.dumps(report,indent=2));print('AUTHORED independent belt',report)
