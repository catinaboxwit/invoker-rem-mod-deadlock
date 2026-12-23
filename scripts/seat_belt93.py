"""Keep the existing thick folded belt over the newly tailored shirt."""
import json
import numpy as np
from scipy.ndimage import maximum_filter1d,gaussian_filter1d
from outfit91_common import *
from garments93_common import rays,backbind,smooth

def finish():
    p=loadplan(93);ctx=Context();content=Path(p['content']);report=json.loads((ROOT/'reports/build93/authoring.json').read_text());d=dm.load(str(content/p['hero_dmx']));body=data(d,mesh(d,'Invoker_Body'));bd=dm.load(str(content/p['belt_dmx']));base=loadplan(92);basebd=dm.load(str(Path(base['content'])/base['belt_dmx']));ends=data(basebd,mesh(basebd,'Hanging_Leather_Ends51'));reference=pose(body['positions'],body['rows'],ctx.ref);endref=pose(ends['positions'],ends['rows'],ctx.ref);endref[:,0]+=report['folded_ends_rigid_reference_translation_m'];roles=np.full(len(body['positions']),-1,int);roles[:len(ctx.source_labels)]=ctx.source_labels;faces=np.flatnonzero(np.isin(roles[body['faces']],[0,1]).all(1));faces=np.unique(np.r_[faces,report['new_white_face_indices']]);origins=endref.copy();origins[:,0]=-.8;direction=np.tile([1.,0,0],(len(origins),1));depth,fi,bc=rays(origins,direction,reference[body['faces'][faces]]);depth-=.8
    need=np.where(np.isfinite(depth),np.maximum(0,depth+.007-endref[:,0]),0)
    grid=np.linspace(endref[:,2].min(),endref[:,2].max(),32);profile=np.zeros(len(grid));step=grid[1]-grid[0]
    for i,z in enumerate(grid):
        near=abs(endref[:,2]-z)<step*1.6
        if near.any():profile[i]=need[near].max()
    profile=maximum_filter1d(profile,3);profile=np.maximum(profile,gaussian_filter1d(profile,1));offset=np.interp(endref[:,2],grid,profile);endref[:,0]+=offset;rows=[];height=.4686986730588609
    for i in range(len(endref)):
        if np.isfinite(depth[i]):row=mix([body['rows'][int(j)] for j in body['faces'][faces[fi[i]]]],bc[i])
        else:row=ends['rows'][i]
        amount=float(smooth((height-.01-endref[i,2])/.09));rows.append(mix([{'pelvis':.4,'spine_0':.6},row],[1-amount,amount]))
    replace_mesh(bd,'Hanging_Leather_Ends51',backbind(endref,rows,ctx.ref),rows,ends['faces'],ends['uv'],p['cape_material']);bd.write(str(content/p['belt_dmx']),'binary',9);report.update(folded_belt_shirt_seating_max_m=float(offset.max()),folded_belt_seating_z_grid=grid.tolist(),folded_belt_seating_profile_m=profile.tolist(),folded_belt_closed_topology_and_uv_preserved=True);(ROOT/'reports/build93/authoring.json').write_text(json.dumps(report,indent=2));print('SEATED93 existing folded belt: maximum forward correction mm',offset.max()*1000)
if __name__=='__main__':finish()
