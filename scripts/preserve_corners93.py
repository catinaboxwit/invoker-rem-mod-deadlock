"""Retain original face-corner identities for untouched facial morph input."""
import json,collections
from outfit91_common import *

def finish():
    p,base=loadplan(93),loadplan(92);content=Path(p['content']);d=dm.load(str(content/p['hero_dmx']));old=dm.load(str(Path(base['content'])/base['hero_dmx']));m,om=mesh(d,'Invoker_Body'),mesh(old,'Invoker_Body');s,os=m['currentState'],om['currentState'];pi=list(os['position$0Indices']);ui=list(os['texcoord$0Indices']);ni=list(os['normal$0Indices']);cpi=list(s['position$0Indices']);cui=list(s['texcoord$0Indices']);cni=list(s['normal$0Indices']);lookup=collections.defaultdict(list)
    def signature(face,ps,us):return tuple(sorted((int(ps[c]),int(us[c])) for c in face))
    for fs in om['faceSets']:
        poly=[]
        for c in fs['faces']:
            if c>=0:poly.append(int(c));continue
            lookup[(fs['material']['mtlName'],signature(poly,pi,ui))].append(poly);poly=[]
    sets=[];kept=added=0
    for fs in m['faceSets']:
        out=[];poly=[]
        for c in fs['faces']:
            if c>=0:poly.append(int(c));continue
            candidates=lookup.get((fs['material']['mtlName'],signature(poly,cpi,cui)))
            if candidates:
                original=candidates[0];mapped=[]
                for c in poly:
                    i=next(j for j in original if pi[j]==cpi[c] and ui[j]==cui[c]);ni[i]=cni[c];mapped.append(i)
                out.extend(mapped+[-1]);kept+=1
            else:
                for c in poly:out.append(len(pi));pi.append(cpi[c]);ui.append(cui[c]);ni.append(cni[c])
                out.append(-1);added+=1
            poly=[]
        sets.append(out)
    seen=set()
    for state in [m['currentState'],*m.get('baseStates',[])]:
        if id(state) in seen:continue
        seen.add(id(state));state['position$0Indices']=dm.make_array(pi,int);state['texcoord$0Indices']=dm.make_array(ui,int);state['normal$0Indices']=dm.make_array(ni,int)
    for fs,faces in zip(m['faceSets'],sets):fs['faces']=dm.make_array(faces,int)
    d.write(str(content/p['hero_dmx']),'binary',9);r=json.loads((ROOT/'reports/build93/authoring.json').read_text());r.update(original_face_corners_preserved=kept,new_white_faces_appended=added);(ROOT/'reports/build93/authoring.json').write_text(json.dumps(r,indent=2));print('PRESERVED93 original face-corner identities',kept,'new',added)
if __name__=='__main__':finish()
