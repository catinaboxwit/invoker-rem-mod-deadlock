"""Back off local paint where it aggravates an already severely strained waist edge."""
import copy,json,shutil
from pathlib import Path
import numpy as np
from cloth_pose46 import Gltf,edge_stats
ROOT=Path(__file__).resolve().parents[1];file=ROOT/'reports/v46_bounded_weights.npz';backup=file.with_name('v46_bounded_weights_prefilter.npz')
if not backup.exists():shutil.copy2(file,backup)
trial=dict(np.load(backup));g=Gltf(ROOT/'assets/compiled_review/v42_open_book.gltf');index=next(i for i,p in enumerate(g.primitives) if p['material']=='invoker_kid_body');p=g.primitives[index];names=np.array([g.nodes[n].get('name','') for n in p['joints']]);mask=np.sum(p['weights']*np.isin(names[p['ids']],['pelvis','spine_0','spine_1']),axis=1)>.5;edges=p['edges'][mask[p['edges']].all(axis=1)];length=np.linalg.norm(p['positions'][edges[:,0]]-p['positions'][edges[:,1]],axis=1);count=len(p['positions']);old=np.zeros((count,len(names)));goal=old.copy()
for k in range(4):np.add.at(old,(np.arange(count),p['ids'][:,k]),p['weights'][:,k]);np.add.at(goal,(np.arange(count),trial[f'ids_{index}'][:,k]),trial[f'weights_{index}'][:,k])
bank=[]
for clip,a in g.anim.items():
    end=max(float(g.acc(s['input'])[-1,0]) for s in a['samplers'])
    for t in np.linspace(0,end,9):
        w=g.worlds(clip,t);v=g.pose(p,w);r=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)/length;bank.append((w,v,r))
blend=np.ones(count)
def variant():
    dense=old+(goal-old)*blend[:,None];ids=np.argsort(-dense,axis=1)[:,:4];weights=np.take_along_axis(dense,ids,axis=1);weights/=weights.sum(axis=1)[:,None];out=copy.copy(p);out.update(ids=ids,weights=weights);return out
for attempt in range(16):
    q=variant();bad=np.zeros(len(edges),bool)
    for w,v,r0 in bank:
        after=g.pose(q,w);r1=np.linalg.norm(after[edges[:,0]]-after[edges[:,1]],axis=1)/length;bad|=((r1>np.maximum(1.75,r0*1.01))|(r1<np.minimum(.45,r0*.99)))
    print('WAIST GUARD',attempt,'edges',int(bad.sum()),flush=True)
    if not bad.any():break
    ids=np.unique(edges[bad]);blend[ids]*=.5;blend[blend<.002]=0
q=variant();trial[f'ids_{index}']=q['ids'];trial[f'weights_{index}']=q['weights'];np.savez_compressed(file,**trial);before=[];after=[]
for w,v,r in bank:before.append(edge_stats(p,v,mask));after.append(edge_stats(p,g.pose(q,w),mask))
report={'affected_vertices':int(np.sum(blend<1)),'waist_worst_p99_before':max(r['p99'] for r in before),'waist_worst_p99_after':max(r['p99'] for r in after),'waist_bad_edge_before':sum(r['above_1_3']+r['below_0_7'] for r in before),'waist_bad_edge_after':sum(r['above_1_3']+r['below_0_7'] for r in after),'remaining_guard_violations':int(bad.sum())};assert report['waist_worst_p99_after']<=report['waist_worst_p99_before']*1.01;(ROOT/'reports/v46_waist_guard.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
