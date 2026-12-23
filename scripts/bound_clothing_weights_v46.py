"""Limit the clothing paint correction over a broad set of compiled poses."""
import copy,json
from pathlib import Path
import numpy as np
from cloth_pose46 import Gltf,edge_stats
ROOT=Path(__file__).resolve().parents[1];g=Gltf(ROOT/'assets/compiled_review/v42_open_book.gltf');trial=np.load(ROOT/'reports/v46_weight_trial_3_40.npz');bank=[]
for clip,a in g.anim.items():
    end=max(float(g.acc(s['input'])[-1,0]) for s in a['samplers'])
    for t in np.linspace(0,end,9):bank.append((clip,float(t),g.worlds(clip,t)))
arrays={};records=[];totals=[]
for index,p in enumerate(g.primitives):
    if f'ids_{index}' not in trial:continue
    count=len(p['positions']);bones=len(p['joints']);old=np.zeros((count,bones));goal=old.copy()
    for k in range(4):
        np.add.at(old,(np.arange(count),p['ids'][:,k]),p['weights'][:,k]);np.add.at(goal,(np.arange(count),trial[f'ids_{index}'][:,k]),trial[f'weights_{index}'][:,k])
    cap=.025 if p['material']=='invoker_kid_body' else .018;blend=np.ones(count);before=[g.pose(p,w) for c,t,w in bank]
    def variant():
        dense=old+(goal-old)*blend[:,None];ids=np.argsort(-dense,axis=1)[:,:4];weights=np.take_along_axis(dense,ids,axis=1);weights/=weights.sum(axis=1)[:,None];q=copy.copy(p);q.update(ids=ids,weights=weights);return q
    for attempt in range(12):
        q=variant();error=np.max(np.stack([np.linalg.norm(g.pose(q,w)-v,axis=1) for (_,_,w),v in zip(bank,before)]),axis=0);bad=error>cap+1e-7
        if not np.any(bad):break
        blend[bad]*=.5
    else:
        blend[bad]=0;q=variant()
    maxmove=0.;badbefore=badafter=0;worstbefore=worstafter=0
    for (clip,t,w),v in zip(bank,before):
        after=g.pose(q,w);statsa=edge_stats(p,v);statsb=edge_stats(p,after);movement=float(np.linalg.norm(after-v,axis=1).max());assert movement<=cap+1e-6;maxmove=max(maxmove,movement);badbefore+=statsa['above_1_3']+statsa['below_0_7'];badafter+=statsb['above_1_3']+statsb['below_0_7'];worstbefore=max(worstbefore,statsa['p99']);worstafter=max(worstafter,statsb['p99']);records.append({'material':p['material'],'clip':clip,'time':t,'before':statsa,'after':statsb,'maximum_surface_change_m':movement})
    arrays[f'ids_{index}']=q['ids'];arrays[f'weights_{index}']=q['weights'];changed=int(np.sum(np.max(abs(np.sort(np.c_[p['ids'],p['weights']],axis=1)-np.sort(np.c_[q['ids'],q['weights']],axis=1)),axis=1)>1e-6));totals.append({'material':p['material'],'max_surface_change_m':maxmove,'bad_edges_before':badbefore,'bad_edges_after':badafter,'worst_p99_before':worstbefore,'worst_p99_after':worstafter});print('BOUNDED',totals[-1],flush=True)
np.savez_compressed(ROOT/'reports/v46_bounded_weights.npz',**arrays);report={'sampled_poses':len(bank),'native_cloth_and_game_graph_executed':False,'geometry_uv_and_textures_unchanged':True,'records':records,'totals':totals};(ROOT/'reports/v46_bounded_weight_review.json').write_text(json.dumps(report,indent=2))
