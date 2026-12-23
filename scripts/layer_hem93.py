"""Make the white under-hem a coupled continuation of the blue cloth."""
import json,collections
import numpy as np
import trimesh
from outfit91_common import *
from garments93_common import Pants,backbind

def finish():
    p=loadplan(93);out=ROOT/'reports/build93';report=json.loads((out/'authoring.json').read_text());ctx=Context();content=Path(p['content']);d=dm.load(str(content/p['hero_dmx']));m=mesh(d,'Invoker_Body');q=data(d,m);points=q['positions'].copy();rows=list(q['rows']);reference=pose(points,rows,ctx.ref);before=reference.copy();baseplan=loadplan(92);base=dm.load(str(Path(baseplan['content'])/baseplan['hero_dmx']));old=data(base,mesh(base,'Invoker_Body'));oldref=pose(old['positions'],old['rows'],ctx.ref);labels=np.full(len(points),-1,int);labels[:len(ctx.source_labels)]=ctx.source_labels;white=set(report['white_source_ids']);bluefaces=q['faces'][(labels[q['faces']]==0).all(1)];active=np.array(report['blue_hem_source_ids']);pants=Pants(ctx)
    # Standing silhouette is a hard tailoring requirement, not a compromise
    # that may be traded away while fitting a difficult motion sample.
    for _ in range(3):
        signed,n=pants.contact(reference[active],ctx.reference);delta=n*np.maximum(0,.004-signed)[:,None];reference[active]+=delta
    groups=collections.defaultdict(list)
    for i in active:groups[tuple(np.round(oldref[i],6))].append(int(i))
    for ids in groups.values():
        if len(ids)<2:continue
        row=mix([rows[i] for i in ids],np.full(len(ids),1/len(ids)));pr=reference[ids].mean(0)
        for i in ids:rows[i]=row;reference[i]=pr
    points[active]=backbind(reference[active],[rows[i] for i in active],ctx.ref)
    # Reattach the fray cards after the final silhouette correction.
    surf=trimesh.Trimesh(before,bluefaces,process=False)
    for card in json.loads((ROOT/'reports/build91/cloth_authoring.json').read_text())['hem_cards']:
        ids=np.array(card['source_ids']);anchor=before[ids[np.argsort(before[ids,2])[-2:]]].mean(0);cp,_,fi=trimesh.proximity.closest_point_naive(surf,anchor[None]);face=bluefaces[int(fi[0])];bc=trimesh.triangles.points_to_barycentric(before[face][None],cp)[0];delta=bc@(reference[face]-before[face]);reference[ids]+=delta;row=mix([rows[i] for i in face],bc)
        for i in ids:rows[i]=row
        points[ids]=backbind(reference[ids],[row]*len(ids),ctx.ref)
    # Weld only for edge connectivity. UV/normals and source indices remain
    # separate, so the blue/gold border retains its authored appearance.
    welded={};keys={};edgefaces=collections.defaultdict(list)
    for i in np.unique(bluefaces):
        key=tuple(np.round(oldref[i],6));keys.setdefault(key,len(keys));welded[int(i)]=keys[key]
    blue_global=np.flatnonzero((labels[q['faces']]==0).all(1))
    for fi in blue_global:
        face=q['faces'][fi]
        for a,b in zip(face,np.roll(face,-1)):edgefaces[tuple(sorted((welded[int(a)],welded[int(b)])))].append((int(a),int(b),int(fi)))
    boundary=[v[0] for v in edgefaces.values() if len(v)==1 and oldref[[v[0][0],v[0][1]],2].max()<.40];assert len(boundary)==32,len(boundary)
    outward=collections.defaultdict(list);face_for_edge={}
    for a,b,fi in boundary:
        c=next(int(i) for i in q['faces'][fi] if i not in (a,b));v=(reference[a]+reference[b])/2-reference[c];v/=max(np.linalg.norm(v),1e-10)
        for i in (a,b):outward[welded[i]].append(v)
        face_for_edge[(a,b)]=fi
    newpoints=list(points);newrows=list(rows);bottom={};new_ids=[]
    for a,b,fi in boundary:
        for i in (a,b):
            key=welded[i]
            if key in bottom:continue
            direction=np.mean(outward[key],axis=0);direction/=max(np.linalg.norm(direction),1e-10);pr=reference[i]+direction*.010;row=rows[i].copy();bottom[key]=len(newpoints);new_ids.append(len(newpoints));newpoints.append(backbind(pr[None],[row],ctx.ref)[0]);newrows.append(row)
    pts=np.array(newpoints);local=(np.linalg.inv(q['frame'])@np.c_[pts/.0254,np.ones(len(pts))].T).T[:,:3];st=m['currentState'];oldpi=np.array(st['position$0Indices']);oldni=np.array(st['normal$0Indices']);oldui=np.array(st['texcoord$0Indices']);uvs=list(st['texcoord$0']);ns=list(st['normal$0']);newpi=oldpi.tolist();newni=oldni.tolist();newui=oldui.tolist();sets=[];old_to_new={};white_faces=[];lining_pairs=[];counter=0
    def add(corners,uv=None,normal=None):
        nonlocal counter
        if uv is None:
            fi=counter;counter+=1;return [*map(int,corners),-1],fi
        for j,c in enumerate(corners):
            if uv is None:newpi.append(int(oldpi[c]));newui.append(int(oldui[c]));newni.append(int(oldni[c]))
            else:
                newpi.append(int(c));newui.append(len(uvs));uvs.append(dm.Vector2(uv[j].tolist()));newni.append(len(ns));ns.append(dm.Vector3(normal[j].tolist()))
        result=[len(newpi)-3,len(newpi)-2,len(newpi)-1,-1];fi=counter;counter+=1;return result,fi
    q_material=q['materials'];original_white=0
    for fs in m['faceSets']:
        output=[]
        for fi,(cc,face) in enumerate(zip(q['corners'],q['faces'])):
            if q_material[fi]!=fs['material']['mtlName']:continue
            if all(int(i) in white for i in face):original_white+=1;continue
            row,newfi=add(cc);output.extend(row);old_to_new[fi]=newfi
        if fs['material']['mtlName'].removesuffix('.vmat').endswith('/invoker_kid_body'):
            for fi in sorted({fi for a,b,fi in boundary}):
                face=q['faces'][fi];cc=q['corners'][fi];uv=np.array([[.44,.11],[.50,.11],[.47,.08]]);normal=-np.array(st['normal$0'])[oldni[cc[::-1]]];row,newfi=add(face[::-1],uv,normal);output.extend(row);white_faces.append(newfi);lining_pairs.append([old_to_new[fi],newfi])
            for a,b,fi in boundary:
                aa,bb=bottom[welded[a]],bottom[welded[b]]
                for face in ([b,a,aa],[b,aa,bb]):
                    n=np.cross(local[face[1]]-local[face[0]],local[face[2]]-local[face[0]]);n/=max(np.linalg.norm(n),1e-10);uv=np.array([[.44,.09],[.50,.09],[.50,.06]])
                    for f,t,nn in ((face,uv,n),(face[::-1],uv[::-1],-n)):
                        row,newfi=add(f,t,np.tile(nn,(3,1)));output.extend(row);white_faces.append(newfi)
        sets.append(output)
    index={n:i for i,n in enumerate(names(d))};ii=[];ww=[]
    for row in newrows:
        rr=list(row.items());ii.extend([index[n] for n,w in rr]+[0]*(4-len(rr)));ww.extend([w for n,w in rr]+[0.]*(4-len(rr)))
    seen=set()
    for state in [m['currentState'],*m.get('baseStates',[])]:
        if id(state) in seen:continue
        seen.add(id(state));state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in local],dm.Vector3);state['position$0Indices']=dm.make_array(newpi,int);state['texcoord$0']=dm.make_array(uvs,dm.Vector2);state['texcoord$0Indices']=dm.make_array(newui,int);state['normal$0']=dm.make_array(ns,dm.Vector3);state['normal$0Indices']=dm.make_array(newni,int);state['blendindices$0']=dm.make_array(ii,int);state['blendweights$0']=dm.make_array(ww,float)
    for fs,faces in zip(m['faceSets'],sets):fs['faces']=dm.make_array(faces,int)
    d.write(str(content/p['hero_dmx']),'binary',9)
    report.update(white_hem_rebuilt_from_blue_boundary=True,old_independent_white_faces_removed=original_white,white_boundary_edges=len(boundary),new_white_position_ids=new_ids,new_white_face_indices=white_faces,white_lining_pairs=lining_pairs,white_visible_extension_m=.010,original_position_count=len(old['positions']),body_changed_position_ids=np.flatnonzero(np.linalg.norm(pts[:len(old['positions'])]-old['positions'],axis=1)>1e-8).tolist(),body_changed_paint_ids=[i for i in range(len(old['rows'])) if newrows[i]!=old['rows'][i]],reference_blue_projection_max_m=float(np.linalg.norm(reference[active]-before[active],axis=1).max()))
    (out/'authoring.json').write_text(json.dumps(report,indent=2));print('COUPLED93 white under-hem:',len(boundary),'edges,',len(new_ids),'new points;',original_white,'independent triangles removed',flush=True)
if __name__=='__main__':finish()
