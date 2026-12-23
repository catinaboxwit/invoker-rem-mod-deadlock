"""Repair the long cape lining and author a shallow, seated gold buckle."""
import copy,hashlib,json,re,shutil
from pathlib import Path
import numpy as np
from PIL import Image
import trimesh
from outfit91_common import *

def ray_front(points,triangles):
    origins=points.copy();origins[:,0]=-.8;out=[]
    aa=triangles[:,0];e1=triangles[:,1]-aa;e2=triangles[:,2]-aa
    direction=np.array([1.,0.,0.]);h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h);valid0=abs(det)>1e-11;inv=np.divide(1.,det,out=np.zeros_like(det),where=valid0)
    for point in origins:
        s=point-aa;u=np.einsum('ij,ij->i',s,h)*inv;q=np.cross(s,e1);v=q[:,0]*inv;t=np.einsum('ij,ij->i',e2,q)*inv;valid=valid0&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)&(t>0)
        assert valid.any(),('band front ray missed',point.tolist())
        j=int(np.where(valid,t,-np.inf).argmax());out.append((float(t[j]-.8),j,np.array([1-u[j]-v[j],u[j],v[j]])))
    return out

def author():
    old=loadplan(91);p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
    p.update(version='0.1.0-runtime-test.92-cape-lining-flush-gold',base='staging/v91_compiled',payload='staging/v92_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_repairs92'),game=str(sdk/'game/citadel_addons/invoker_rem_repairs92'),compiled_physics_preserve_build=91,compiled_front_tie_geometry_patch=False)
    content=Path(p['content']);shutil.copytree(Path(old['content']),content,dirs_exist_ok=True);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);out=ROOT/'reports/build92';out.mkdir(exist_ok=True)
    protected={}
    for build in (89,90,91):
        report=json.loads((ROOT/f'reports/v{build}_package_audit.json').read_text());path=Path(report['modsite_zip']);assert hashlib.sha256(path.read_bytes()).hexdigest()==report['modsite_zip_sha256'];protected[str(path)]=report['modsite_zip_sha256']
    d=dm.load(str(content/p['hero_dmx']));m=mesh(d,'PersonaCape60_Main');a=data(d,m)
    # The original lining has a separate narrow purple UV island. Its geometry
    # was distorted independently of the grey fabric/gold border by the old fit.
    lining=(a['uv'][:,:,0].min(1)>.90)&(a['uv'][:,:,0].max(1)<.96)&(a['uv'][:,:,1].max(1)<.16)
    assert lining.sum()==208 and (~lining).sum()==344
    original=dm.load(str(next((ROOT/'reports/build60/original/dota_cape').glob('*.dmx'))));og=data(original,next(e for e in original.elements if e.type=='DmeMesh'));assert len(og['positions'])==len(a['positions'])
    outer_faces=a['faces'][~lining];outer_corners=a['corners'][~lining];inner_uv=[];distances=[]
    for face in outer_faces:
        side=np.sign(og['positions'][face,1].mean());candidates=np.flatnonzero(lining & (np.sign(og['positions'][a['faces']].mean(1)[:,1])==side));faces=a['faces'][candidates];surface=trimesh.Trimesh(og['positions'],faces,process=False)
        cp,dist,fi=trimesh.proximity.closest_point_naive(surface,og['positions'][face]);bc=trimesh.triangles.points_to_barycentric(og['positions'][faces[fi]],cp);uv=np.einsum('ni,nij->nj',bc,a['uv'][candidates[fi]]);inner_uv.append(uv[::-1]);distances.extend(dist.tolist())
    inner_uv=np.array(inner_uv);seen=set()
    for state in [m['currentState'],*m.get('baseStates',[])]:
        if id(state) in seen:continue
        seen.add(id(state));pi=np.array(state['position$0Indices']);ni=np.array(state['normal$0Indices']);ui=np.array(state['texcoord$0Indices']);nn=list(state['normal$0']);tt=list(state['texcoord$0']);newpi=[];newni=[];newui=[]
        for cc in outer_corners:
            newpi.extend(pi[cc].tolist());newni.extend(ni[cc].tolist());newui.extend(ui[cc].tolist())
        for cc,uv in zip(outer_corners,inner_uv):
            for corner,t in zip(cc[::-1],uv):
                newpi.append(int(pi[corner]));newni.append(len(nn));nn.append(dm.Vector3((-np.array(state['normal$0'][ni[corner]])).tolist()));newui.append(len(tt));tt.append(dm.Vector2(t.tolist()))
        state['position$0Indices']=dm.make_array(newpi,int);state['normal$0Indices']=dm.make_array(newni,int);state['texcoord$0Indices']=dm.make_array(newui,int);state['normal$0']=dm.make_array(nn,dm.Vector3);state['texcoord$0']=dm.make_array(tt,dm.Vector2)
    m['faceSets'][0]['faces']=dm.make_array([i for j in range(688) for i in (3*j,3*j+1,3*j+2,-1)],int)
    d.write(str(content/p['hero_dmx']),'binary',9)

    ctx=Context();bd=dm.load(str(content/p['belt_dmx']));band=data(bd,mesh(bd,'Leather_Belt50'));gold=data(bd,mesh(bd,'Gold_Buckle50'));bandref=pose(band['positions'],band['rows'],ctx.ref);goldref=pose(gold['positions'],gold['rows'],ctx.ref);target=goldref.copy();sample=goldref.copy();height=json.loads((ROOT/'reports/build91/belt_authoring.json').read_text())['target_waist_center_reference_m'][2];width=.0623155772686;sample[:,2]=np.clip(sample[:,2],height-width/2+.002,height+width/2-.002)
    hits=ray_front(sample,bandref[band['faces']]);profile=(goldref[:,0]-goldref[:,0].min())/np.ptp(goldref[:,0]);rows=[]
    for i,(depth,fi,bc) in enumerate(hits):
        target[i,0]=depth+.001+profile[i]*.006;rows.append(mix([band['rows'][int(j)] for j in band['faces'][fi]],bc))
    matrices=skin_matrices(rows,ctx.ref);points=np.einsum('nij,nj->ni',np.linalg.inv(matrices),np.c_[target,np.ones(len(target))])[:,:3];remap={int(i):j for j,i in enumerate(gold['used'])};faces=np.array([[remap[int(i)] for i in f] for f in gold['faces']]);assert len(gold['used'])==len(points)
    ensure_bones(bd,d,{n for row in rows for n in row});replace_mesh(bd,'Gold_Buckle50',points,rows,faces,gold['uv'],p['buckle_material']);bd.write(str(content/p['belt_dmx']),'binary',9)
    folder=content/'materials/models/invoker_rem/repairs92';folder.mkdir(exist_ok=True);Image.new('RGB',(8,8),(230,195,95)).save(folder/'gold_base.png');Image.new('L',(8,8),0).save(folder/'black.png')
    mat=content/p['buckle_material'];values=dict(re.findall(r'"([^"\n]+)"\s+"([^"\n]*)"',mat.read_text()));values.update(TextureColor1='materials/models/invoker_rem/repairs92/gold_base.png',TextureRimLightMask1='materials/models/invoker_rem/repairs92/black.png',TextureSelfIllumMask1='materials/models/invoker_rem/repairs92/black.png',F_SELF_ILLUM='0');mat.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in values.items())+'}\n')
    report={'base_build':91,'protected_archives':protected,'long_old_triangles':552,'long_new_triangles':688,'outer_old_face_indices':np.flatnonzero(~lining).tolist(),'old_lining_face_indices':np.flatnonzero(lining).tolist(),'paired_surface_triangles':344,'outer_positions_and_paint_unchanged':True,'lining_same_positions_and_paint_as_outer':True,'lining_opposite_winding':True,'lining_uv_from_original_dota':True,'original_lining_projection_max_source_m':max(distances),'buckle_profile_depth_m':.006,'buckle_seat_clearance_m':.001,'buckle_reference_positions':target.tolist(),'buckle_band_contacts':[{'triangle':fi,'barycentric':bc.tolist(),'sample_reference':sample[i].tolist(),'base_depth':depth} for i,(depth,fi,bc) in enumerate(hits)],'buckle_band_rows':rows,'gold_base_srgb':[230,195,95],'metalness':1,'roughness':89/255,'emission':0,'rim_mask':0,'new_physics_controls_or_guards':0}
    (ROOT/'config/runtime_v92_plan.json').write_text(json.dumps(p,indent=2));(out/'authoring.json').write_text(json.dumps(report,indent=2));print('AUTHORED92: 344 paired cape faces; 6mm buckle seated1mm on belt; uniform gold')
if __name__=='__main__':author()
