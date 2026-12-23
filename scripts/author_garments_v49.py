"""Correct the actual waist and outer-panel surfaces rather than radial averages."""
import copy,json,re,shutil,math
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize,walk
from cloth_pose46 import Gltf
from surface_match47 import match
from v23_native import dm,euler
from scipy.spatial.transform import Rotation as R
from garment_frames47 import native_pose_bank,bind_world
from garment_surface49 import ray_hits,waist_masks,row_weights,merged_weights

old=json.loads((ROOT/'config/runtime_v48_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.49-waist-cape-surface-fit',base='staging/v48_compiled',payload='staging/v49_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_surface49'),game=str(sdk/'game/citadel_addons/invoker_rem_surface49'),hero_dmx='models/invoker_rem/surface49/body_surface.dmx');source=Path(old['content']);content=Path(p['content']);content.mkdir(parents=True,exist_ok=True);text=(source/p['hero_model']).read_text();doc=parse_kv3(text)
for node in walk(doc):
    for value in node.values():
        if isinstance(value,str) and len(value)<240 and (source/value).is_file():
            target=content/value;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,target)
g=Gltf(ROOT/'assets/compiled_review/v48_garments.gltf');g46=Gltf(ROOT/'assets/compiled_review/v46_clothing.gltf');bodypart=next(q for q in g.primitives if q['material']=='invoker_kid_body');cape=next(q for q in g.primitives if q['material']=='invoker_kid_cape');selections={}
for mat,part in [('body',bodypart),('cape',cape)]:
    ref=next(q for q in g46.primitives if q['material']==part['material']);mapping=match(ref,part);components=json.loads((ROOT/f'reports/v47_components_invoker_kid_{mat}.json').read_text());selections[mat]=[mapping[c['ids']] for c in components]
brown,blue,shirt=waist_masks(bodypart,selections['body'][0]);wrap=brown|blue;wrapids=np.flatnonzero(wrap);points=bodypart['positions'][wrapids];center=np.array([0.,0.,-.11]);origins=np.tile(center,(len(points),1));origins[:,1]=points[:,1];directions=points-origins;directions/=np.linalg.norm(directions,axis=1)[:,None];shirtfaces=bodypart['faces'][shirt[bodypart['faces']].all(axis=1)];rays=ray_hits(points,origins,directions,bodypart['positions'][shirtfaces]);plans={};clearance=.018
for k,i in enumerate(wrapids):
    point=bodypart['positions'][i];radius=np.linalg.norm(point-origins[k]);hit,face,bary=rays[k];amount=.025 if brown[i] else .025*float(np.clip((point[1]-.27)/.20,0,1));target=point+directions[k]*amount;row=row_weights(g,bodypart,i)
    if hit is not None:
        target=point+directions[k]*max(amount,hit+clearance-radius);surface=merged_weights(g,bodypart,shirtfaces[face],bary);surface={n:w for n,w in surface.items() if n in ('pelvis','spine_0','spine_1','spine_2','spine_3')};s=sum(surface.values())
        if s>.8:
            blend=1. if brown[i] else float(np.clip((point[1]-.38)/.10,0,1));row={n:(1-blend)*row.get(n,0)+blend*surface.get(n,0)/s for n in set(row)|set(surface)}
    plans[int(i)]=(target,row)
# Source waist folds that cross the brown strap are tucked into its inner edge.
# Keep this small and confined to the last shirt rows, preserving the blouse above.
shirtplans={}
for i in np.flatnonzero(shirt&(bodypart['positions'][:,1]<.59)):
    point=bodypart['positions'][i];radial=point-center;radial[1]=0;radial/=np.linalg.norm(radial);fade=float(np.clip((.59-point[1])/.08,0,1));shirtplans[int(i)]=(point-radial*.014*fade,row_weights(g,bodypart,i))
outerids=np.r_[selections['cape'][3],selections['cape'][4]];capeplans={};removed_cross=[]
for i in outerids:
    point=cape['positions'][i].astype(float);row=row_weights(g,cape,int(i));side=1 if i in set(selections['cape'][3]) else -1;cols=(4,3) if side>0 else (0,1);free=float(np.clip((.79-point[1])/.18,0,1));free=free*free*(3-2*free)
    # Keep the true shoulder attachment; lower side panels may use only their
    # own rails, never the center panel, opposite side, arm or clavicle.
    retained={n:w for n,w in row.items() if any(n.startswith(f'iv_cloth_cape_{col}_') for col in cols)};total=sum(retained.values())
    if total>1e-6:targetrow={n:w/total for n,w in retained.items()}
    else:
        level=int(np.clip(round((.77-point[1])/.14),1,3));targetrow={f'iv_cloth_cape_{cols[0]}_{level}':.5,f'iv_cloth_cape_{cols[1]}_{level}':.5}
    newrow={n:(1-free)*row.get(n,0)+free*targetrow.get(n,0) for n in set(row)|set(targetrow)}
    updated=point.copy();updated[0]=side*max(abs(point[0]),.205*free);updated[2]=min(point[2],point[2]*(1-free)+min(point[2],-.315)*free)
    curl=float(np.clip((.43-point[1])/.16,0,1));curl=curl*curl*(3-2*curl);updated+=np.array([side*.025*curl,.045*curl,-.035*curl]);shift=updated-point;length=np.linalg.norm(shift)
    if length>.12:updated=point+shift*(.12/length)
    capeplans[int(i)]=(point,{'spine_3':1.})
    removed_cross.append({'vertex':int(i),'free':free,'inner_weight_before':sum(w for n,w in row.items() if n.startswith('iv_cloth_cape_2_')),'inner_weight_after':sum(w for n,w in newrow.items() if n.startswith('iv_cloth_cape_2_'))})
body=dm.load(str(source/old['hero_dmx']));model=next(e for e in body.elements if e.type=='DmeModel');joints=[j.name for j in model['jointList']];jindex={n:i for i,n in enumerate(joints)};changes=[]
for mesh in [e for e in body.elements if e.type=='DmeMesh']:
    if mesh.name not in ('Invoker_Body','Invoker_Cape','Invoker_Shoulder'):continue
    v=mesh['currentState'];positions=np.array(v['position$0']);gp=positions[:,[0,2,1]]*.0254;gp[:,2]*=-1;ids=np.array(v['blendindices$0']).reshape(-1,4);weights=np.array(v['blendweights$0']).reshape(-1,4);edited=0;maxshift=0.
    if mesh.name=='Invoker_Body':part=bodypart;allplans={**shirtplans,**plans}
    elif mesh.name=='Invoker_Cape':part=cape;allplans=capeplans
    else:
        part=cape;allplans={}
        # Buckle and front hanging accessories follow the newly offset band.
        for i in np.r_[selections['cape'][6],selections['cape'][9],selections['cape'][10]]:
            point=cape['positions'][i];k=int(np.argmin(np.linalg.norm(bodypart['positions'][wrapids]-point,axis=1)));j=int(wrapids[k]);shift=plans[j][0]-bodypart['positions'][j];fade=float(np.clip((point[1]-.25)/.2,0,1));allplans[int(i)]=(point+shift*fade,row_weights(g,cape,int(i)))
    keys=np.array(list(allplans));tree=cKDTree(part['positions'][keys])
    for i,point in enumerate(gp):
        distance,k=tree.query(point)
        if distance>2e-5:continue
        target,row=allplans[int(keys[k])];shift=np.linalg.norm(target-point);row=sorted(((n,w) for n,w in row.items() if w>1e-7),key=lambda x:-x[1])[:4];total=sum(w for n,w in row);ids[i]=[jindex[n] for n,w in row]+[0]*(4-len(row));weights[i]=[w/total for n,w in row]+[0.]*(4-len(row));positions[i]=[target[0]/.0254,-target[2]/.0254,target[1]/.0254];edited+=1;maxshift=max(maxshift,float(shift))
    v['position$0']=dm.make_array([dm.Vector3(q.tolist()) for q in positions],dm.Vector3);v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(weights.flatten().tolist(),float);changes.append({'mesh':mesh.name,'edited_positions':edited,'max_rest_shift_m':maxshift})
dest=content/p['hero_dmx'];dest.parent.mkdir(parents=True,exist_ok=True);body.write(str(dest),'binary',9);nodes=doc['rootNode']['children'];next(n for n in nodes if n['_class']=='RenderMeshList')['children'][0]['filename']=p['hero_dmx'];soft=next(n for n in nodes if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children'];outercols=(0,1,3,4)
cape_goals=[]
raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);out=content/p['hero_model'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v49_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'config/v49_surface_fit.json').write_text(json.dumps({'cape_goals':cape_goals,'changes':changes,'brown_vertices':int(brown.sum()),'blue_vertices':int(blue.sum()),'shirt_tuck_vertices':len(shirtplans),'actual_triangle_hits':sum(h[0] is not None for h in rays),'cape_weight_corrections':removed_cross},indent=2));print('AUTHORED',changes,'brown/blue',brown.sum(),blue.sum(),'actual shirt hits',sum(h[0] is not None for h in rays))
