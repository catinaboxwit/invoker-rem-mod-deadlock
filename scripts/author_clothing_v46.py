"""Transfer bounded clothing paint back to the unchanged native DMX mesh."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from runtime_common import ROOT,parse_kv3,serialize,walk
from v23_native import dm
from cloth_pose46 import Gltf

old=json.loads((ROOT/'config/runtime_v44_plan.json').read_text());p=copy.deepcopy(json.loads((ROOT/'config/runtime_v45_plan.json').read_text()));sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.46-clothing-skin-stability',base='staging/v45_compiled',payload='staging/v46_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_clothing46'),game=str(sdk/'game/citadel_addons/invoker_rem_clothing46'),hero_dmx='models/invoker_rem/clothing46/body_clothing.dmx',seeds=[p['hero_model']],compile_sources=[p['hero_model']],native_patches=[]);source=Path(old['content']);content=Path(p['content']);content.mkdir(parents=True,exist_ok=True);text=(source/p['hero_model']).read_text();doc=parse_kv3(text)
for node in walk(doc):
    for value in node.values():
        if isinstance(value,str) and len(value)<240 and (source/value).is_file():
            out=content/value;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,out)
g=Gltf(ROOT/'assets/compiled_review/v42_open_book.gltf');trial=np.load(ROOT/'reports/v46_bounded_weights.npz');body=dm.load(str(source/old['hero_dmx']));model=next(e for e in body.elements if e.type=='DmeModel');joints=[j.name for j in model['jointList']];lookup={n:i for i,n in enumerate(joints)};report=[]
for mesh in [e for e in body.elements if e.type=='DmeMesh']:
    if mesh.name not in ('Invoker_Body','Invoker_Cape','Invoker_Shoulder','Invoker_Sleeves'):continue
    material={'Invoker_Body':'invoker_kid_body','Invoker_Cape':'invoker_kid_cape','Invoker_Shoulder':'invoker_kid_cape','Invoker_Sleeves':'invoker_kid_sleeves'}[mesh.name];index=next(i for i,p in enumerate(g.primitives) if p['material']==material);part=g.primitives[index];names=[g.nodes[n].get('name','') for n in part['joints']];tree=cKDTree(part['positions']);v=mesh['currentState'];positions=np.array(v['position$0']);points=positions[:,[0,2,1]]*.0254;points[:,2]*=-1;count=len(positions);nc=v['jointCount'];oldids=np.array(v['blendindices$0']).reshape(count,nc);oldweights=np.array(v['blendweights$0']).reshape(count,nc);weights=oldweights.copy();ids=oldids.copy();active=set()
    for fs in mesh['faceSets']:
        if fs['material']['mtlName'].split('/')[-1].removesuffix('.vmat')!=material:continue
        active.update(int(v['position$0Indices'][i]) for i in fs['faces'] if i>=0)
    distances,nearest=tree.query(points,k=8);assert distances[list(active),0].max()<2e-5,(mesh.name,float(distances[list(active),0].max()));changed=0
    for i in sorted(active):
        original={joints[k]:float(w) for k,w in zip(oldids[i],oldweights[i]) if w>1e-7};candidates=[int(k) for d,k in zip(distances[i],nearest[i]) if d<2e-5]
        def cost(k):
            row={names[n]:float(w) for n,w in zip(part['ids'][k],part['weights'][k]) if w>1e-7};return sum(abs(original.get(n,0)-row.get(n,0)) for n in set(original)|set(row))
        k=min(candidates,key=cost);assert cost(k)<.025,(mesh.name,i,cost(k));new={names[n]:float(w) for n,w in zip(trial[f'ids_{index}'][k],trial[f'weights_{index}'][k]) if w>1e-7};norm=sum(new.values());new={n:w/norm for n,w in new.items()};diff=sum(abs(original.get(n,0)-new.get(n,0)) for n in set(original)|set(new))
        current={names[n]:float(w) for n,w in zip(part['ids'][k],part['weights'][k]) if w>1e-7}
        if sum(abs(current.get(n,0)-new.get(n,0)) for n in set(current)|set(new))<1e-5:continue
        if any(n.startswith('iv_cloth') or n.startswith(('finger','hand','ankle','head','neck')) for n in original):continue
        rows=sorted(new.items(),key=lambda t:-t[1]);assert len(rows)<=4;ids[i]=[lookup[n] for n,w in rows]+[0]*(4-len(rows));weights[i]=[w for n,w in rows]+[0.]*(4-len(rows));changed+=1
    v['jointCount']=4;v['blendindices$0']=dm.make_array(ids.flatten().tolist(),int);v['blendweights$0']=dm.make_array(weights.flatten().tolist(),float);report.append({'mesh':mesh.name,'changed_vertices':changed,'vertices':count,'maximum_reference_match_m':float(distances[list(active),0].max())})
dest=content/p['hero_dmx'];dest.parent.mkdir(parents=True,exist_ok=True);body.write(str(dest),'binary',9);nodes=doc['rootNode']['children'];next(n for n in nodes if n['_class']=='RenderMeshList')['children'][0]['filename']=p['hero_dmx'];raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);out=content/p['hero_model'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(raw);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v46_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/v46_source_changes.json').write_text(json.dumps({'changes':report,'only_skin_weights_changed':True,'positions_normals_uv_topology_materials_morphs_skeleton_preserved':True},indent=2));print('AUTHORED',report)
