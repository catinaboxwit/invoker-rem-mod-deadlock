"""Read-only diagnostic for posed buckle/tail contact."""
import numpy as np,json
from outfit91_common import *
from buckle94_common import crossings
ctx=Context();g=Gltf(ROOT/'assets/compiled_review/v94_garments.gltf');sample=next(s for s in ctx.bank if s['clip']=='dash_ground' and abs(s['time']-.2777833342552185)<1e-6);w=constrained_worlds(g,sample['clip'],sample['time']);gp=g.pose(g.primitives[10],w);ep=g.pose(g.primitives[11],w);hits=crossings(gp,g.primitives[10]['faces'],ep,g.primitives[11]['faces']);p=loadplan(94);d=dm.load(str(Path(p['content'])/p['belt_dmx']));q=data(d,mesh(d,'Hanging_Leather_Ends51'));part=g.primitives[11];native=(ctx.frame@np.c_[part['positions'],np.ones(len(part['positions']))].T).T[:,:3];_,ids=cKDTree(q['positions']).query(native);locked=set(json.loads((ROOT/'reports/build94/authoring.json').read_text())['folded_end_locked_vertices']);ref=pose(q['positions'],q['rows'],ctx.ref)
for fi in sorted(set(h[1] for h in hits)):
    face=part['faces'][fi];src=ids[face];print('endface',fi,'ids',src.tolist(),'locked',[int(i) in locked for i in src],'ref',np.round(ref[src],4).tolist(),'rows',[q['rows'][int(i)] for i in src])
for fi in sorted(set(h[0] for h in hits)):
    tri=gp[g.primitives[10]['faces'][fi]];print('goldface',fi,'area',np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))/2)
