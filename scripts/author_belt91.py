"""Original-size buckle/tails and a solid clothing-following leather band."""
import json,copy
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from outfit91_common import *

def rays(origins,directions,triangles):
    result=[];aa=triangles[:,0];e1=triangles[:,1]-aa;e2=triangles[:,2]-aa
    for start in range(0,len(origins),64):
        o=origins[start:start+64];d=directions[start:start+64];h=np.cross(d[:,None,:],e2[None]);det=np.einsum('tj,ntj->nt',e1,h);valid=abs(det)>1e-10;inv=np.divide(1.,det,out=np.zeros_like(det),where=valid);s=o[:,None,:]-aa[None];u=np.einsum('ntj,ntj->nt',s,h)*inv;q=np.cross(s,e1[None]);v=np.einsum('nj,ntj->nt',d,q)*inv;t=np.einsum('tj,ntj->nt',e2,q)*inv;valid&=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)&(t>0)&(t<1.2);depth=np.where(valid,t,-np.inf);ii=depth.argmax(1)
        for k,j in enumerate(ii):result.append((float(depth[k,j]),int(j),[1-float(u[k,j])-float(v[k,j]),float(u[k,j]),float(v[k,j])]))
    return result
def front(points,triangles):
    origins=points.copy();origins[:,0]=-.8;directions=np.tile([1.,0.,0.],(len(points),1));hits=rays(origins,directions,triangles);return np.array([h[0]-.8 for h in hits]),hits
def bodyrow(ctx,face,bary):
    rows=[{ctx.g.nodes[ctx.body['joints'][int(j)]]['name']:float(w) for j,w in zip(ctx.body['ids'][i],ctx.body['weights'][i]) if w>1e-8} for i in face];return mix(rows,bary)
def backbind(points,rows,ref):return np.einsum('nij,nj->ni',np.linalg.inv(skin_matrices(rows,ref)),np.c_[points,np.ones(len(points))])[:,:3]
def close_sheet(points,rows,faces,uv,thickness):
    # Existing front trim sheets retain their silhouette/UV; side walls give
    # each open surface actual volume. Coincident source seams are welded first.
    coords,ix=np.unique(np.round(points,7),axis=0,return_inverse=True);groups=[np.flatnonzero(ix==i) for i in range(len(coords))];rr=[rows[int(g[0])] for g in groups];ff=ix[faces];keep=np.array([len(set(f))==3 for f in ff]);ff=ff[keep];tex=uv[keep]
    # Several original trim patches touch at a single point. A positional weld
    # turns those into pinched boundary vertices, so split their triangle fans
    # before extruding side walls. Each fan becomes a separate closed shell.
    cv=list(coords)
    for v in range(len(coords)):
        pending=set(np.flatnonzero((ff==v).any(1)).tolist());fans=[]
        while pending:
            fan={pending.pop()};todo=list(fan)
            while todo:
                fi=todo.pop();others=set(ff[fi])-{v};near={j for j in pending if others.intersection(ff[j])}
                pending-=near;fan|=near;todo.extend(near)
            fans.append(fan)
        for fan in fans[1:]:
            new=len(cv);cv.append(coords[v]);rr.append(rr[v])
            for fi in fan:ff[fi,ff[fi]==v]=new
    coords=np.array(cv);n=normals(coords,ff)
    # These are front hanging straps. Preserve folds but orient the two shell
    # surfaces consistently toward the wearer/front instead of inverting depth.
    n[n[:,0]<0]*=-1;bad=np.linalg.norm(n,axis=1)<.5;n[bad]=[1,0,0]
    outer=coords+n*thickness;points=np.r_[outer,coords];N=len(coords);allfaces=[];alluv=[];edges=collections.defaultdict(list)
    for f,t in zip(ff,tex):
        allfaces.append(f.tolist());alluv.append(t.tolist());allfaces.append((f[::-1]+N).tolist());alluv.append(t[::-1].tolist())
        for k in range(3):edges[tuple(sorted((int(f[k]),int(f[(k+1)%3]))))].append((int(f[k]),int(f[(k+1)%3]),t[k],t[(k+1)%3]))
    hard=[]
    for es in edges.values():
        if len(es)!=1:continue
        a,b,ua,ub=es[0]
        for f,t in (([a,a+N,b+N],[ua,ua,ub]),([a,b+N,b],[ua,ub,ub])):hard.append(len(allfaces));allfaces.append(f);alluv.append(np.array(t).tolist())
    return points,rr+rr,np.array(allfaces),np.array(alluv),hard

def orient_solids(points,faces,uv):
    parent=list(range(len(points)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for face in faces:
        for a,b in zip(face,np.roll(face,1)):parent[find(int(a))]=find(int(b))
    groups=collections.defaultdict(list)
    for i,face in enumerate(faces):groups[find(int(face[0]))].append(i)
    for ii in groups.values():
        tri=points[faces[ii]];volume=float(np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6)
        if volume<0:faces[ii]=faces[ii,::-1];uv[ii]=uv[ii,::-1]
    return faces,uv

ctx=Context();p=loadplan(91);content=Path(p['content']);d=dm.load(str(content/p['belt_dmx']));ogdoc=dm.load(str(next((ROOT/'reports/build60/original/dota_shoulder').glob('*.dmx'))));og=data(ogdoc,next(m for m in ogdoc.elements if m.type=='DmeMesh'));gold_old=data(ctx.belt,mesh(ctx.belt,'Gold_Buckle50'));ends_old=data(ctx.belt,mesh(ctx.belt,'Hanging_Leather_Ends51'));gold_ids=map_original(gold_old,og);end_ids=map_original(ends_old,og);gold_original=og['positions'][gold_ids]*SCALE;ends_original=og['positions'][end_ids]*SCALE
gog=Gltf(ROOT/'assets/invoker_persona/full/invoker_kid.gltf');ob=gog.primitives[0];on=np.array([gog.nodes[j]['name'] for j in ob['joints']]);support=(np.isin(on[ob['ids']],['pelvis','spine_0','spine_1','spine_2','spine_3'])*ob['weights']).sum(1);opos=ob['positions'][:,[2,0,1]]*SCALE;uv=ob['uv'];gc=gold_original.mean(0);mask=(uv[:,0]%1>.066)&(uv[:,0]%1<.612)&(uv[:,1]>.405)&(uv[:,1]<.474)&(support>.8)&(abs(opos[:,2]-gc[2])<.09);waist=opos[mask];zlo,zhi=np.quantile(waist[:,2],[.05,.95]);width=float(zhi-zlo);ogheight=float(np.median(waist[:,2]));assert .045<width<.085,width
# Original torso center from its waist slice, avoiding front-biased UV sampling.
slicepts=[]
for tri in opos[ob['faces'][(support[ob['faces']]>.5).all(1)]]:
    for a,b in zip(tri,np.roll(tri,1,axis=0)):
        if (a[2]-ogheight)*(b[2]-ogheight)<0:slicepts.append(a+(b-a)*(ogheight-a[2])/(b[2]-a[2]))
slicepts=np.array(slicepts);ogcenter=(slicepts[:,:2].min(0)+slicepts[:,:2].max(0))/2
oldband=data(ctx.belt,mesh(ctx.belt,'Leather_Belt50'));oldbandref=pose(oldband['positions'],oldband['rows'],ctx.ref);center=oldbandref.mean(0);height=float(np.median(oldbandref[:,2]));center[2]=height
angles=np.linspace(0,2*np.pi,64,endpoint=False);radial=np.c_[np.cos(angles),np.sin(angles),np.zeros(64)];profile=np.zeros(64);rows=[];bandu=[];bodyref=ctx.reference['body'];tri=bodyref[ctx.shirtfaces]
for z in np.linspace(height-width/2,height+width/2,7):
    origin=np.tile(center,(64,1));origin[:,2]=z;hits=rays(origin,radial,tri)
    assert all(np.isfinite(h[0]) for h in hits),('shirt waist ray miss',z)
    profile=np.maximum(profile,[h[0] for h in hits])
origin=np.tile(center,(64,1));hits=rays(origin,radial,tri)
for t,fi,bc in hits:
    row=bodyrow(ctx,ctx.shirtfaces[fi],bc);torso={n:w for n,w in row.items() if n in ('pelvis','spine_0','spine_1','spine_2')};rows.append(quantize(torso if torso else {'pelvis':.4,'spine_0':.6}));bandu.append(float(np.array(bc)@ctx.body['uv'][ctx.shirtfaces[fi],0])%1)
for _ in range(4):profile=np.maximum(profile,(np.roll(profile,1)+2*profile+np.roll(profile,-1))/4)
thickness=.004;bevel=.0008;section=np.array([[0,width/2-bevel],[bevel,width/2],[thickness-bevel,width/2],[thickness,width/2-bevel],[thickness,-width/2+bevel],[thickness-bevel,-width/2],[bevel,-width/2],[0,-width/2+bevel]])
bandref=np.array([center+radial[i]*(profile[i]+.0045+dr)+[0,0,dz] for i in range(64) for dr,dz in section]);bandrows=[];band_contacts=[]
for i in range(64):
    origins=np.tile(center,(8,1));origins[:,2]+=section[:,1]
    for k,(t,fi,bc) in enumerate(rays(origins,np.tile(radial[i],(8,1)),tri)):
        assert np.isfinite(t)
        bandref[i*8+k]=center+radial[i]*(t+.0045+section[k,0])+[0,0,section[k,1]]
        bandrows.append(bodyrow(ctx,ctx.shirtfaces[fi],bc))
        band_contacts.append((fi,bc))
band=backbind(bandref,bandrows,ctx.ref);directions=np.array([np.linalg.inv(m[:3,:3])@radial[i//8] for i,m in enumerate(skin_matrices(bandrows,ctx.ref))]);radial_adjust=np.zeros(64);fit_history=[]
contact_faces=ctx.shirtfaces[[v[0] for v in band_contacts]];contact_bc=np.array([v[1] for v in band_contacts]);t0=bodyref[contact_faces];normal0=np.cross(t0[:,1]-t0[:,0],t0[:,2]-t0[:,0]);contact_sign=np.sign((normal0*np.repeat(radial,8,axis=0)).sum(1))
for iteration in range(8):
    shift=np.zeros(512)
    for sample in ctx.bank:
        mats=skin_matrices(bandrows,sample['deltas']);pp=np.einsum('nij,nj->ni',mats,np.c_[band,np.ones(len(band))])[:,:3];tt=sample['body'][contact_faces];cp=(tt*contact_bc[:,:,None]).sum(1);n=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);n=n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-10)*contact_sign[:,None];signed=((pp-cp)*n).sum(1);v=np.einsum('nij,nj->ni',mats[:,:3,:3],directions);derivative=(v*n).sum(1);needed=np.maximum(0,.0045-signed);shift=np.maximum(shift,needed/np.maximum(derivative,.25))
    dr=shift.reshape(64,8).max(1)
    assert dr.max()<.04,('unexpected band contact fit',float(dr.max()))
    if dr.max()<.00005:break
    for _ in range(2):dr=np.maximum(dr,(np.roll(dr,1)+np.roll(dr,-1))/2)
    band+=directions*np.repeat(dr,8)[:,None];radial_adjust+=dr;fit_history.append(float(dr.max()))
bf=[];bu=[]
for i in range(64):
    j=(i+1)%64
    for k in range(8):
        l=(k+1)%8;v=lambda q,r:1-(.405+(.474-.405)*(.5-section[r,1]/width));u0,u1=bandu[i],bandu[j]
        if abs(u0-u1)>.5:
            if u0<u1:u0+=1
            else:u1+=1
        for f,t in (([i*8+k,j*8+k,j*8+l],[[u0,v(i,k)],[u1,v(j,k)],[u1,v(j,l)]]),([i*8+k,j*8+l,i*8+l],[[u0,v(i,k)],[u1,v(j,l)],[u0,v(i,l)]])):bf.append(f);bu.append(t)
bf=np.array(bf);bu=np.array(bu)
bf,bu=orient_solids(band,bf,bu)

# Restore the original end silhouettes, translated as one assembly to the new
# waist. Following the actual cloth replaces the old uniform-waist paint.
endref=ends_original.copy();endref[:,:2]+=center[:2]-ogcenter;endref[:,2]+=height-ogheight;band_reference=pose(band,bandrows,ctx.ref);fit_reference_triangles=np.r_[bodyref[ctx.clothesfaces],band_reference[bf]];depth,hits=front(endref,fit_reference_triangles);endrows=[];top=endref[:,2].max()
for i,(dep,h) in enumerate(zip(depth,hits)):
    if np.isfinite(dep):
        row=bodyrow(ctx,ctx.clothesfaces[h[1]],h[2]) if h[1]<len(ctx.clothesfaces) else mix([bandrows[j] for j in bf[h[1]-len(ctx.clothesfaces)]],h[2]);endref[i,0]=max(endref[i,0],dep+.0045)
    else:row=quantize({'pelvis':.4,'spine_0':.6})
    endrows.append(row)
ends=backbind(endref,endrows,ctx.ref);enddir=np.array([np.linalg.inv(m[:3,:3])@[1.,0.,0.] for m in skin_matrices(endrows,ctx.ref)]);adj=[set() for _ in ends]
remap={int(i):j for j,i in enumerate(ends_old['used'])};ef=np.array([[remap[int(i)] for i in f] for f in ends_old['faces']]);euv=ends_old['uv'].copy()
for f in ef:
    for a,b in zip(f,np.roll(f,1)):adj[a].add(int(b));adj[b].add(int(a))
end_adjust=np.zeros(len(ends));end_history=[]
end_contacts=[(h[1],h[2]) for h in hits];endbc=np.array([h[1] for h in end_contacts]);endface=np.array([h[0] for h in end_contacts]);endtri0=fit_reference_triangles[endface];endnorm0=np.cross(endtri0[:,1]-endtri0[:,0],endtri0[:,2]-endtri0[:,0]);endsign=np.sign(endnorm0[:,0]);endsign[endsign==0]=1
for iteration in range(8):
    shift=np.zeros(len(ends))
    for sample in ctx.bank:
        mats=skin_matrices(endrows,sample['deltas']);pp=np.einsum('nij,nj->ni',mats,np.c_[ends,np.ones(len(ends))])[:,:3];band_pose=pose(band,bandrows,sample['deltas']);tt=np.r_[sample['body'][ctx.clothesfaces],band_pose[bf]][endface];cp=(tt*endbc[:,:,None]).sum(1);n=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);n=n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-10)*endsign[:,None];signed=((pp-cp)*n).sum(1);velocity=np.einsum('nij,nj->ni',mats[:,:3,:3],enddir);derivative=(velocity*n).sum(1);required=np.maximum(0,.0045-signed);shift=np.maximum(shift,required/np.maximum(derivative,.25))
    assert shift.max()<.04,('unexpected tail contact fit',float(shift.max()))
    if shift.max()<.00005:break
    for _ in range(3):shift=np.maximum(shift,np.array([np.mean(shift[list(a)]) if a else shift[i] for i,a in enumerate(adj)]))
    ends+=enddir*shift[:,None];end_adjust+=shift;end_history.append(float(shift.max()))
# Solidify in reference space, then back-bind each paired skin vertex.
endref=pose(ends,endrows,ctx.ref);solid,solidrows,solidfaces,soliduv,hard=close_sheet(endref,endrows,ef,euv,.003);solid=backbind(solid,solidrows,ctx.ref)
solidfaces,soliduv=orient_solids(solid,solidfaces,soliduv)

# Recover the uniformly scaled, already-circular original medallion. Rigid
# existing-bone binding keeps its outline circular while bending at the waist.
gref=gold_original.copy();gref[:,1]+=center[1]-ogcenter[1];gref[:,2]+=height-ogheight;placed=pose(band,bandrows,ctx.ref);frontband=float(placed[:,0].max());gref[:,0]+=frontband+.001-float(gref[:,0].min());gold_trials=[]
goldtri0=np.r_[bodyref[ctx.clothesfaces],placed[bf]];gold_depth,goldhits=front(gref,goldtri0);goldvalid=np.isfinite(gold_depth);goldface=np.array([h[1] for h in goldhits]);goldbc=np.array([h[2] for h in goldhits]);gn0=np.cross(goldtri0[goldface,1]-goldtri0[goldface,0],goldtri0[goldface,2]-goldtri0[goldface,0]);goldsign=np.sign(gn0[:,0]);goldsign[goldsign==0]=1
for bone in ('spine_0','pelvis'):
    grow=[{bone:1.} for _ in gref];base=backbind(gref,grow,ctx.ref);direction=np.linalg.inv(ctx.ref[bone][:3,:3])@[1.,0.,0.];extra=0.
    for sample in ctx.bank:
        pp=pose(base,grow,sample['deltas']);band_pose=pose(band,bandrows,sample['deltas']);tt=np.r_[sample['body'][ctx.clothesfaces],band_pose[bf]][goldface];cp=(tt*goldbc[:,:,None]).sum(1);normal=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);normal=normal/np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-10)*goldsign[:,None];gain=normal@(sample['deltas'][bone][:3,:3]@direction);required=np.where(goldvalid,.003-((pp-cp)*normal).sum(1),0);extra=max(extra,float((np.maximum(required,0)/np.maximum(gain,.25)).max()))
    gold_trials.append((extra,bone,base+direction*extra,grow))
extra,bone,gpoints,grows=min(gold_trials,key=lambda x:x[0]);gfremap={int(i):j for j,i in enumerate(gold_old['used'])};gf=np.array([[gfremap[int(i)] for i in f] for f in gold_old['faces']]);guv=gold_old['uv'].copy()

ensure_bones(d,ctx.hero,{n for row in [*bandrows,*solidrows,*grows] for n in row});replace_mesh(d,'Leather_Belt50',band,bandrows,bf,bu,p['belt_leather_material']);replace_mesh(d,'Hanging_Leather_Ends51',solid,solidrows,solidfaces,soliduv,p['cape_material']);replace_mesh(d,'Gold_Buckle50',gpoints,grows,gf,guv,p['buckle_material']);d.write(str(content/p['belt_dmx']),'binary',9)
report={'base_build':90,'original_uniform_scale':SCALE,'original_buckle_width_height_m':np.ptp(gold_original,axis=0)[1:].tolist(),'original_waist_height_m':ogheight,'original_band_width_m':width,'band_segments':64,'band_thickness_m':.004,'tail_thickness_m':.003,'minimum_fit_margin_m':.0045,'target_waist_center_reference_m':center.tolist(),'band_fit_iterations':fit_history,'band_max_additional_radial_m':float(radial_adjust.max()),'tail_fit_iterations':end_history,'tail_max_additional_forward_m':float(end_adjust.max()),'tail_adjustments_m':end_adjust.tolist(),'original_tail_extent_m':np.ptp(ends_original,axis=0).tolist(),'new_tail_reference_extent_m':np.ptp(endref,axis=0).tolist(),'tail_reference_points':endref.tolist(),'gold_rigid_existing_bone':bone,'gold_extra_reference_forward_m':extra,'gold_trials':[(e,b) for e,b,_,_ in gold_trials],'triangles':{'band':len(bf),'tails':len(solidfaces),'buckle':len(gf)},'new_simulated_bones_or_guards':0,'all_fit_surfaces_exclude_hands_arms_and_head':True};(ROOT/'reports/build91/belt_authoring.json').write_text(json.dumps(report,indent=2));np.savez(ROOT/'reports/build91/belt_fit.npz',band_points=band,band_faces=bf,tail_points=solid,tail_faces=solidfaces,gold_points=gpoints,gold_faces=gf);print('AUTHORED91 band width/thickness cm',width*100,.4,'tails',len(solidfaces),'tri; band/tail max fitting cm',radial_adjust.max()*100,end_adjust.max()*100,'gold rigid',bone,flush=True)
