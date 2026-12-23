"""Restore body cutouts, attach hem cards, and scale the complete front bow."""
import copy,json,re,shutil,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
import trimesh
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from v23_native import dm,hierarchy,worlds,transform
from outfit91_common import *

ctx=Context();old=ctx.plan;p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.91-belt-bow-hem',base='staging/v90_compiled',payload='staging/v91_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_outfit91'),game=str(sdk/'game/citadel_addons/invoker_rem_outfit91'),compiled_physics_preserve_build=90,compiled_front_tie_geometry_patch=True)
content=Path(p['content']);shutil.copytree(Path(old['content']),content,dirs_exist_ok=True);out=ROOT/'reports/build91';out.mkdir(exist_ok=True);(ROOT/'config/runtime_v91_plan.json').write_text(json.dumps(p,indent=2));protected={}
for build in (89,90):
    a=json.loads((ROOT/f'reports/v{build}_package_audit.json').read_text());file=Path(a['modsite_zip']);assert hashlib.sha256(file.read_bytes()).hexdigest()==a['modsite_zip_sha256'];protected[str(file)]=a['modsite_zip_sha256']

# Technical channel restoration: retain the current authored RGB and copy only
# the original opacity data. No painting or image synthesis is involved.
lib=sdk/'content/citadel_addons/invoker_rem_garments21'
def material_values(path):return dict(re.findall(r'"([^"\n]+)"\s+"([^"\n]*)"',path.read_text()))
def write_material(path,values):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in values.items())+'}\n')
bodymat=material_values(lib/'models/invoker_rem/invoker_kid_body.vmat')
for key,value in bodymat.items():
    if key.startswith('Texture') and not value.startswith('['):
        src=lib/value
        if not src.exists():src=sdk/'content/citadel_addons/invoker_rem'/value
        assert src.exists(),src
        dst=content/value;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
rgb=Image.open(content/bodymat['TextureColor1']).convert('RGB');alpha=Image.open(ROOT/'assets/invoker_persona/full/invoker_kid_body_color_psd_77bd4cde.png').getchannel('A');assert rgb.size==alpha.size
rgba=rgb.convert('RGBA');rgba.putalpha(alpha);texture='materials/models/invoker_rem/outfit91/body_cutout.png';(content/texture).parent.mkdir(parents=True,exist_ok=True);rgba.save(content/texture);bodymat.update(TextureColor1=texture,F_ALPHA_TEST='1',g_flAlphaTestReference='0.5');write_material(content/'models/invoker_rem/invoker_kid_body.vmat',bodymat)
leather=copy.deepcopy(bodymat);leather.pop('F_ALPHA_TEST');leather.pop('g_flAlphaTestReference');leather.update(TextureMetalness1='[0 0 0 0]',TextureRoughness1='[0.65 0.65 0.65 0]');p['belt_leather_material']='models/invoker_rem/outfit91/leather.vmat';write_material(content/p['belt_leather_material'],leather)
gold=material_values(content/old['cape_material']);gold.update(TextureMetalness1='[1 1 1 0]',TextureRoughness1='[0.35 0.35 0.35 0]');p['buckle_material']='models/invoker_rem/outfit91/gold.vmat';write_material(content/p['buckle_material'],gold)
from materials_outfit91 import finish
finish(content,p)

d=dm.load(str(content/p['hero_dmx']));m=mesh(d,'Invoker_Body');part=data(d,m);s=m['currentState'];ns=names(d);index={n:i for i,n in enumerate(ns)};ref=pose(part['positions'],part['rows'],ctx.ref);surface=ctx.reference['body'];proxy=trimesh.Trimesh(surface,ctx.shirtfaces,process=False);newpos=part['positions'].copy();newrows=copy.deepcopy(part['rows']);hem_records=[]
for label,comp in enumerate(ctx.components):
    if label<4 or comp['vertices']!=4 or comp['center'][1]>=.37:continue
    ids=np.flatnonzero(ctx.source_labels==label)
    if not len(ids):continue
    face_ids=np.flatnonzero(np.isin(part['faces'],ids).all(1))
    if not len(face_ids):continue
    uv=part['uv'][face_ids].reshape(-1,2);v=1-uv[:,1];u=uv[:,0]%1
    # The original frayed hem uses its dedicated cutout tile at the bottom of
    # the atlas, not the broad blue-shirt UV island above it.
    if not ((v>.95)&(u<.65)).any():continue
    rootids=ids[np.argsort(ref[ids,2])[-min(2,len(ids)):]];anchor=ref[rootids].mean(0);cp,dist,fi=trimesh.proximity.closest_point_naive(proxy,anchor[None]);triangle=ctx.shirtfaces[int(fi[0])];bc=trimesh.triangles.points_to_barycentric(surface[triangle][None],cp)[0];rows=[]
    for vi in triangle:
        rows.append({ctx.g.nodes[ctx.body['joints'][int(j)]]['name']:float(w) for j,w in zip(ctx.body['ids'][vi],ctx.body['weights'][vi]) if w>1e-8})
    row=mix(rows,bc);mat=sum(w*ctx.ref[n] for n,w in row.items());inv=np.linalg.inv(mat)
    for i in ids:newrows[i]=row;newpos[i]=(inv@np.r_[ref[i],1])[:3]
    hem_records.append({'component':label,'source_ids':ids.tolist(),'reference_root_surface_distance_mm':float(dist[0]*1000),'new_row':row})
changed=np.flatnonzero(np.linalg.norm(newpos-part['positions'],axis=1)>1e-9);paint_ids=np.unique(np.r_[*[r['source_ids'] for r in hem_records]]).astype(int);assert len(hem_records)>0
for ds in m.get('deltaStates',[]):assert not set(paint_ids)&set(ds.get('position$0Indices',[]))
M=part['frame'];local=(np.linalg.inv(M)@np.c_[newpos/.0254,np.ones(len(newpos))].T).T[:,:3];ii=[];ww=[]
for row in newrows:
    row=list(row.items());ii.extend([index[n] for n,w in row]+[0]*(4-len(row)));ww.extend([w for n,w in row]+[0.]*(4-len(row)))
state_ids=set();normal_appends=0
for state in [m['currentState'],*m.get('baseStates',[])]:
    if id(state) in state_ids:continue
    state_ids.add(id(state));state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in local],dm.Vector3);state['blendindices$0']=dm.make_array(ii,int);state['blendweights$0']=dm.make_array(ww,float);pi=np.array(state['position$0Indices']);ni=list(state['normal$0Indices']);norm=[np.array(v) for v in state['normal$0']];oldnorm=list(norm);paintset=set(paint_ids)
    for c,i in enumerate(pi):
        if int(i) not in paintset:continue
        oldM=sum(w*ctx.ref[n] for n,w in part['rows'][int(i)].items());newM=sum(w*ctx.ref[n] for n,w in newrows[int(i)].items());n=np.linalg.inv(M[:3,:3])@np.linalg.inv(newM[:3,:3])@oldM[:3,:3]@M[:3,:3]@oldnorm[ni[c]];n/=np.linalg.norm(n);ni[c]=len(norm);norm.append(n);normal_appends+=1
    state['normal$0']=dm.make_array([dm.Vector3(v.tolist()) for v in norm],dm.Vector3);state['normal$0Indices']=dm.make_array(ni,int)

components=json.loads((ROOT/'reports/cape_transfer/cape_structure_analysis.json').read_text())['visible_parts']['dota_shoulder']['components'];bow_ids=np.array(sorted({i for c in components if c['component'] in (3,12,13) for i in c['ids']}));bow=mesh(d,'PersonaCape60_CollarBowTie');points=np.array(bow['currentState']['position$0'])*.0254;top=points[bow_ids,2].max();pivot=points[bow_ids[points[bow_ids,2]>top-.002]].mean(0)
seen=set()
for state in [bow['currentState'],*bow.get('baseStates',[])]:
    if id(state) in seen:continue
    seen.add(id(state));v=np.array(state['position$0']);v[bow_ids]=(pivot+(v[bow_ids]*.0254-pivot)*1.4)/.0254;state['position$0']=dm.make_array([dm.Vector3(x.tolist()) for x in v],dm.Vector3)
tie_names={'iv_cloth_dota_tie_0','iv_cloth_dota_tie_1'}
def scale_tie_bind(doc):
    js,parents=hierarchy(model(doc));oldw=worlds(js,parents);neww={n:x.copy() for n,x in oldw.items()}
    for name in tie_names:neww[name][:3,3]=(pivot+(oldw[name][:3,3]*.0254-pivot)*1.4)/.0254
    for name in tie_names:
        local=np.linalg.inv(neww[parents[name]])@neww[name] if name in parents else neww[name];q=Rotation.from_matrix(local[:3,:3]).as_quat();js[name]['transform']['position']=dm.Vector3(local[:3,3].tolist());js[name]['transform']['orientation']=dm.Quaternion(q.tolist())
        for bs in model(doc)['baseStates']:
            for t in bs['transforms']:
                if t.name==name:t['position']=dm.Vector3(local[:3,3].tolist());t['orientation']=dm.Quaternion(q.tolist())
scale_tie_bind(d);d.write(str(content/p['hero_dmx']),'binary',9)
for group in (0,4,5,8):
    path=content/f'models/invoker_rem/personacape60/proxy_{group}.dmx';q=dm.load(str(path));scale_tie_bind(q)
    if group==8:
        pm=next(e for e in q.elements if e.type=='DmeMesh');seen=set()
        for st in [pm['currentState'],*pm.get('baseStates',[])]:
            if id(st) in seen:continue
            seen.add(id(st));v=np.array(st['position$0'])*.0254;v=pivot+(v-pivot)*1.4;st['position$0']=dm.make_array([dm.Vector3(x.tolist()) for x in v/.0254],dm.Vector3)
        # Scale only dimensional cloth paint; preserve force/mass/damping paint.
        for st in [pm['currentState']]:
            for key in ('cloth_collision_radius$0','cloth_ground_collision_radius$0','cloth_stray_radius$0'):
                if key in st:st[key]=dm.make_array((np.array(st[key])*1.4).tolist(),float)
    q.write(str(path),'binary',9)
(ROOT/'config/runtime_v91_plan.json').write_text(json.dumps(p,indent=2));shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True)
report={'base_build':90,'protected_archives':protected,'body_opacity_restored':True,'body_rgb_unchanged':bool(np.array_equal(np.array(rgb),np.array(rgba)[:,:,:3])),'alpha_cutoff':.5,'hem_cards':hem_records,'hem_changed_source_positions':changed.tolist(),'hem_changed_source_paint_ids':paint_ids.tolist(),'hem_reference_world_shape_preserved':True,'hem_normal_appends':normal_appends,'bow_scale':1.4,'bow_source_ids':bow_ids.tolist(),'bow_pivot_native_m':pivot.tolist(),'front_tie_proxy':8,'front_tie_bones':sorted(tie_names),'new_simulation_nodes_or_guards':0};(out/'cloth_authoring.json').write_text(json.dumps(report,indent=2));print('AUTHORED91 cutout; hem cards',len(hem_records),'paint vertices',len(paint_ids),'; front bow',len(bow_ids),'vertices scaled1.4')
