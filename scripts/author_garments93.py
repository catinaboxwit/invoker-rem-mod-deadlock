"""Tailor shirt layers and a smooth sturdy belt; preserve Build92 simulation."""
import copy,json,hashlib,shutil,collections
import numpy as np
import trimesh
from outfit91_common import *
from garments93_common import smooth,rays,backbind,hem_row,Pants,fit_hem,subdivide_white
from author_repairs92 import ray_front

def author():
    ctx=Context();old=loadplan(92);p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.93-layered-hems-sturdy-belt',base='staging/v92_compiled',payload='staging/v93_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_garments93'),game=str(sdk/'game/citadel_addons/invoker_rem_garments93'),compiled_physics_preserve_build=92)
    content=Path(p['content']);shutil.copytree(Path(old['content']),content,dirs_exist_ok=True);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);out=ROOT/'reports/build93';out.mkdir(exist_ok=True);(ROOT/'config/runtime_v93_plan.json').write_text(json.dumps(p,indent=2));protected={}
    for build in (89,90,91,92):
        r=json.loads((ROOT/f'reports/v{build}_package_audit.json').read_text());file=Path(r['modsite_zip']);assert hashlib.sha256(file.read_bytes()).hexdigest()==r['modsite_zip_sha256'];protected[str(file)]=r['modsite_zip_sha256']
    d=dm.load(str(content/p['hero_dmx']));m=mesh(d,'Invoker_Body');labels=ctx.source_labels;q=data(d,m);original_ref=pose(q['positions'],q['rows'],ctx.ref);target=original_ref.copy();rows=copy.deepcopy(q['rows']);N=len(rows);waist=np.array(json.loads((ROOT/'reports/build91/belt_authoring.json').read_text())['target_waist_center_reference_m']);height=waist[2];width=.0623155772686;waistrow={'pelvis':.4,'spine_0':.6}
    bd=dm.load(str(content/p['belt_dmx']));band=data(bd,mesh(bd,'Leather_Belt50'));oldbandref=pose(band['positions'],band['rows'],ctx.ref);columns=oldbandref.reshape(64,8,3);angles=np.arange(64)*2*np.pi/64;direction=np.c_[np.cos(angles),np.sin(angles),np.zeros(64)];radius=np.linalg.norm(columns.mean(1)[:,:2]-waist[:2],axis=1)-.002
    # A low-order closed profile removes the inherited shirt dents/ripples.
    design=np.c_[np.ones(64),np.cos(angles),np.sin(angles),np.cos(2*angles),np.sin(2*angles)];coeff=np.linalg.lstsq(design,radius,rcond=None)[0];profile=design@coeff
    thickness=.006;bevel=.001;section=np.array([[0,width/2-bevel],[bevel,width/2],[thickness-bevel,width/2],[thickness,width/2-bevel],[thickness,-width/2+bevel],[thickness-bevel,-width/2],[bevel,-width/2],[0,-width/2+bevel]])
    newbandref=np.array([waist+direction[i]*(profile[i]+dr)+[0,0,dz] for i in range(64) for dr,dz in section]);bandrows=[waistrow.copy() for _ in newbandref];newband=backbind(newbandref,bandrows,ctx.ref);replace_mesh(bd,'Leather_Belt50',newband,bandrows,band['faces'],band['uv'],p['belt_leather_material'])
    # Fit the hidden shirt contact strip to the band's inside, rather than
    # making rigid leather reproduce every depression in the cloth.
    brown_faces=np.flatnonzero((labels[q['faces']]==0).all(1)&(q['uv'][:,:,1].min(1)>.532)&(q['uv'][:,:,1].max(1)<.596));brown=set(np.unique(q['faces'][brown_faces]).tolist());blue=np.flatnonzero((labels==0)&(original_ref[:,2]<height+.06));hem=set(np.flatnonzero((labels==0)&(original_ref[:,2]<height-width/2-.004)).tolist());white=set(np.flatnonzero(np.isin(labels,[4,6,7])).tolist())
    def prof(phi):return np.array([1,np.cos(phi),np.sin(phi),np.cos(2*phi),np.sin(2*phi)])@coeff
    contact=[]
    for i in blue:
        z=original_ref[i,2];dz=abs(z-height);blend=1. if i in brown else float(1-smooth((dz-width/2)/.02))
        if blend<=0:continue
        v=original_ref[i,:2]-waist[:2];r=np.linalg.norm(v);phi=np.arctan2(v[1],v[0]);wanted=prof(phi)-.0005;target[i,:2]+=v/max(r,1e-8)*(wanted-r)*blend;rows[i]=mix([rows[i],waistrow],[1-blend,blend]);contact.append(int(i))
    for i in hem:rows[i]=hem_row(target[i],height)
    # Normalize the isolated white flaps to the blue hem, retaining a small
    # visible under-layer instead of the old leg-driven asymmetric long tabs.
    for label in (4,6,7):
        ids=np.flatnonzero(labels==label);zmin,zmax=target[ids,2].min(),target[ids,2].max();side=np.sign(target[ids,1].mean());candidate=np.array(sorted(hem));candidate=candidate[(np.sign(target[candidate,0]-waist[0])==(-1 if label==4 else 1))&((np.sign(target[candidate,1])==side) if label!=4 else np.ones(len(candidate),bool))];bottom=float(target[candidate,2].min())-.008;span=min(.14,zmax-zmin);target[ids,2]=bottom+(target[ids,2]-zmin)/(zmax-zmin)*span
        for i in ids:rows[i]=hem_row(target[i],height)
    points=q['positions'].copy();active=sorted(set(contact)|hem|white);points[active]=backbind(target[active],[rows[i] for i in active],ctx.ref);pants=Pants(ctx)
    blue_fit=fit_hem(points,rows,hem,.009,ctx,pants)
    # Place white cloth between the fitted blue shell and the pants in the
    # reference pose. Both layers use the same spatial paint rule thereafter.
    white_ids=np.array(sorted(white));posed=pose(points,rows,ctx.ref);sides=np.where(posed[white_ids,1]>=0,'L','R');surf,rad,dirs,origin=pants.query(posed[white_ids],ctx.reference,sides);blue_tri=posed[q['faces'][(labels[q['faces']]==0).all(1)]];outer,_,_=rays(origin,dirs,blue_tri);lower=surf+.003;upper=np.where(np.isfinite(outer),outer-.003,surf+.012);upper=np.maximum(upper,lower);wanted=np.maximum(lower,np.minimum(rad,upper));hit=np.isfinite(surf);posed[white_ids[hit]]=origin[hit]+dirs[hit]*wanted[hit,None];points[white_ids]=backbind(posed[white_ids],[rows[i] for i in white_ids],ctx.ref)
    white_fit=[] # Rebuilt as a coupled under-hem after the blue silhouette fit.
    # Carry the alpha-cutout fray cards with the corresponding blue attachment.
    fray=json.loads((ROOT/'reports/build91/cloth_authoring.json').read_text())['hem_cards'];posed=pose(points,rows,ctx.ref);oldsurf=trimesh.Trimesh(original_ref,q['faces'][(labels[q['faces']]==0).all(1)],process=False);bluefaces=np.array(oldsurf.faces);frayids=[]
    for card in fray:
        ids=np.array(card['source_ids']);anchor=original_ref[ids[np.argsort(original_ref[ids,2])[-2:]]].mean(0);cp,dist,fi=trimesh.proximity.closest_point_naive(oldsurf,anchor[None]);face=bluefaces[int(fi[0])];bc=trimesh.triangles.points_to_barycentric(original_ref[face][None],cp)[0];delta=bc@(posed[face]-original_ref[face]);row=mix([rows[i] for i in face],bc)
        for i in ids:rows[i]=row
        points[ids]=backbind(original_ref[ids]+delta,[row]*len(ids),ctx.ref);frayids.extend(ids.tolist())
    # Preserve all source indices/morph data. Append rotated garment normals,
    # leaving old normal indices available for facial morph references.
    changed=np.flatnonzero(np.linalg.norm(points-q['positions'],axis=1)>1e-8);paint_changed=np.array([i for i in range(N) if rows[i]!=q['rows'][i]],int);edited=set(changed)|set(paint_changed);local=(np.linalg.inv(q['frame'])@np.c_[points/.0254,np.ones(N)].T).T[:,:3];oldlocal=np.array(m['currentState']['position$0']);newnorm=normals(local,q['faces']);oldnorm=normals(oldlocal,q['faces']);indices={n:i for i,n in enumerate(names(d))};ii=[];ww=[]
    for row in rows:
        r=list(row.items());ii.extend([indices[n] for n,w in r]+[0]*(4-len(r)));ww.extend([w for n,w in r]+[0.]*(4-len(r)))
    seen=set()
    for st in [m['currentState'],*m.get('baseStates',[])]:
        if id(st) in seen:continue
        seen.add(id(st));st['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in local],dm.Vector3);st['blendindices$0']=dm.make_array(ii,int);st['blendweights$0']=dm.make_array(ww,float);pi=np.array(st['position$0Indices']);ni=list(st['normal$0Indices']);nn=list(st['normal$0'])
        from scipy.spatial.transform import Rotation
        for c,i in enumerate(pi):
            if int(i) not in edited:continue
            n=np.array(st['normal$0'][ni[c]]);a,b=oldnorm[i],newnorm[i]
            if np.linalg.norm(a)>.5 and np.linalg.norm(b)>.5:n=Rotation.align_vectors([b],[a])[0].apply(n)
            n/=max(np.linalg.norm(n),1e-10);ni[c]=len(nn);nn.append(dm.Vector3(n.tolist()))
        st['normal$0']=dm.make_array(nn,dm.Vector3);st['normal$0Indices']=dm.make_array(ni,int)
    for delta in m.get('deltaStates',[]):assert not edited&set(delta.get('position$0Indices',[]))
    d.write(str(content/p['hero_dmx']),'binary',9)
    # Re-seat the shallow buckle and translate the folded leather assembly as
    # one piece; its thickness and shape are preserved.
    gold=data(bd,mesh(bd,'Gold_Buckle50'));goldref=pose(gold['positions'],gold['rows'],ctx.ref);sample=goldref.copy();sample[:,2]=np.clip(sample[:,2],height-width/2+.002,height+width/2-.002);newhit=ray_front(sample,newbandref[band['faces']]);oldhit=ray_front(sample,oldbandref[band['faces']]);goldref[:,0]+=[a[0]-b[0] for a,b in zip(newhit,oldhit)];grow=[waistrow.copy() for _ in goldref];replace_mesh(bd,'Gold_Buckle50',backbind(goldref,grow,ctx.ref),grow,gold['faces'],gold['uv'],p['buckle_material'])
    ends=data(bd,mesh(bd,'Hanging_Leather_Ends51'));endref=pose(ends['positions'],ends['rows'],ctx.ref);mount=endref[np.argsort(endref[:,2])[-20:]].mean(0);mount[2]=height;newdepth=ray_front(mount[None],newbandref[band['faces']])[0][0];olddepth=ray_front(mount[None],oldbandref[band['faces']])[0][0];endref[:,0]+=newdepth-olddepth;endpoints=backbind(endref,ends['rows'],ctx.ref);replace_mesh(bd,'Hanging_Leather_Ends51',endpoints,ends['rows'],ends['faces'],ends['uv'],p['cape_material']);bd.write(str(content/p['belt_dmx']),'binary',9)
    from PIL import Image
    import re
    folder=content/'materials/models/invoker_rem/garments93';folder.mkdir(exist_ok=True);Image.new('RGB',(8,8),(128,128,255)).save(folder/'leather_normal.png');Image.new('L',(8,8),166).save(folder/'leather_roughness.png');mat=content/p['belt_leather_material'];values=dict(re.findall(r'"([^"\n]+)"\s+"([^"\n]*)"',mat.read_text()));values.update(TextureNormal1='materials/models/invoker_rem/garments93/leather_normal.png',TextureRoughness1='materials/models/invoker_rem/garments93/leather_roughness.png');mat.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in values.items())+'}\n')
    report={'base_build':92,'user_choice':'geometry_and_animation_driven_folds_keep_solver_unchanged','protected_archives':protected,'body_changed_position_ids':changed.tolist(),'body_changed_paint_ids':paint_changed.tolist(),'white_source_ids':sorted(white),'blue_hem_source_ids':sorted(hem),'shirt_contact_source_ids':contact,'fray_source_ids':frayids,'blue_fit_iterations':blue_fit,'white_fit_iterations':white_fit,'band_thickness_m':thickness,'band_width_m':width,'band_profile_fourier_coefficients':coeff.tolist(),'band_common_skin':waistrow,'band_closed_unchanged_topology':True,'band_shirt_contact_gap_m':.0005,'hem_pants_margin_blue_m':.009,'hem_pants_margin_white_m':.003,'folded_ends_rigid_reference_translation_m':newdepth-olddepth,'new_simulated_bones_or_guards':0,'native_game_executed':False};(out/'authoring.json').write_text(json.dumps(report,indent=2));print('AUTHORED93',len(changed),'body points; smooth6mm band; unchanged solver',flush=True)
    from layer_hem93 import finish
    finish()
    from finish_contact93 import finish as contact
    contact()
    from seat_belt93 import finish as seat
    seat()
    from preserve_corners93 import finish as preserve
    preserve()
if __name__=='__main__':author()
