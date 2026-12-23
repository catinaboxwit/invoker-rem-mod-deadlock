"""Bounded repeated-fire particle occupancy using actual compiled emitter data.

Worst-case lifetimes, independent of native endcap or culling callbacks. This is
an offline emission/decay calculation, not a native engine or GPU stress test.
"""
import json,math
import numpy as np
from runtime_common import ROOT
data=json.loads((ROOT/'reports/v38_compiled_particles.json').read_text());cfg=json.loads((ROOT/'config/v38_elemental_shot.json').read_text());profiles=[]
def number(v,default=0.):
 if isinstance(v,(float,int)):return float(v)
 assert v.get('m_nType','PF_TYPE_LITERAL')=='PF_TYPE_LITERAL';return v.get('m_flLiteralValue',default)
for row in cfg['particle_changes']:
 d=data[row['target']];life=d.get('m_flConstantLifespan',1.)
 for o in d.get('m_Initializers',[]):
  if o['_class']=='C_INIT_InitFloat' and o.get('m_nOutputField',3)==1:
   v=o['m_InputValue'];life=max(v.get('m_flLiteralValue',0),v.get('m_flRandomMin',0),v.get('m_flRandomMax',0))
 continuous=[e for e in d['m_Emitters'] if e['_class']=='C_OP_ContinuousEmitter'];rate=sum(number(e['m_flEmitRate']) for e in continuous);duration=max([number(e['m_flEmissionDuration']) for e in continuous]+[0.]);burst=sum(number(e['m_nParticlesToEmit']) for e in d['m_Emitters'] if e['_class']=='C_OP_InstantaneousEmitter');profiles.append({'path':row['target'],'mode':row['mode'],'life':life,'duration':duration,'rate':rate,'burst':burst,'capacity':d.get('m_nMaxParticles',1000),'cleanup_seconds':duration+life})
maxcleanup=max(x['cleanup_seconds'] for x in profiles);assert maxcleanup<=1.250001
duration=np.array([x['duration'] for x in profiles]);life=np.array([x['life'] for x in profiles]);rate=np.array([x['rate'] for x in profiles]);burst=np.array([x['burst'] for x in profiles]);capacity=np.array([x['capacity'] for x in profiles]);rows=[]
for shots_per_second,fps in ((12,30),(12,60),(12,144),(30,60)):
 seconds=180.;lastshot=seconds-1/shots_per_second;peak=0;windows={60:0,120:0,180:0};final=0
 for tick in range(math.ceil((seconds+maxcleanup+.1)*fps)):
  time=tick/fps;last=min(math.floor((time+1e-8)*shots_per_second),round(seconds*shots_per_second)-1);first=max(0,math.ceil((time-maxcleanup)*shots_per_second));ages=time-np.arange(first,last+1,dtype=float)/shots_per_second
  if ages.size:
   a=ages[:,None];alive_cont=np.maximum(0,np.floor(np.minimum(a,duration)*rate+1e-7)-np.floor(np.maximum(0,a-life)*rate+1e-7));alive_burst=np.where((a>=0)&(a<life),burst,0);alive=np.minimum(capacity,alive_cont+alive_burst);count=int(alive.sum())
  else:count=0
  peak=max(peak,count)
  for end in windows:
   if end-5<=time<end:windows[end]=max(windows[end],count)
  if time>lastshot+maxcleanup+.02:assert count==0,(shots_per_second,fps,time,count)
  final=count
 assert final==0;assert max(windows.values())-min(windows.values())<max(10,peak*.02),(fps,windows)
 rows.append({'continuous_fire_seconds':seconds,'shots_per_second':shots_per_second,'simulation_fps':fps,'total_shots':round(seconds*shots_per_second),'worst_case_peak_particles_travel_plus_hits':peak,'late_window_peaks':windows,'remaining_particles_after_cleanup':final})
report={'passed':True,'compiled_emitter_profiles':profiles,'maximum_independent_cleanup_seconds':maxcleanup,'stress_profiles':rows,'no_late_growth_or_unbounded_emission':True,'all_particles_clear_without_host_endcap':True,'test_model':'Actual compiled rate/duration/capacity with worst-case per-particle lifetimes; every shot also generates one hit burst. Does not execute native particle simulation, pooling or GPU rendering.','native_sustained_fire_game_tested':False};(ROOT/'reports/v38_cleanup_review.json').write_text(json.dumps(report,indent=2));print('BOUNDED CLEANUP PASSED',sum(x['total_shots'] for x in rows),'shots;',len(rows),'profiles; TTL',maxcleanup)
