"""Cross-brace the sleeve openings and compile the refitted original case straps."""
import copy,json,math,re,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from inspect_secondary_motion import read
plan=json.loads((ROOT/'config/runtime_v22_plan.json').read_text());old=json.loads((ROOT/'config/runtime_v21_plan.json').read_text());CONTENT=Path(plan['content']);GAME=Path(plan['game']);SDK=ROOT.parent/'tools/Reduced_CSDK_13'
text=(Path(old['content'])/old['hero_model']).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children'];soft=next(n for n in nodes if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n.get('name')=='cloth')['children']
sleeve=json.loads((ROOT/'config/v14_sleeve_drape.json').read_text());points={n:p for c in sleeve['chains'] for n,p in zip(c['bones'],c['points_m'])}
frames=[];new_springs=[]
for n in cloth:
 if n.get('_class')!='ClothChain' or not n.get('name','').startswith('persona_sleeve_'):continue
 rows=n['chain']['joints']
 for i,row in enumerate(rows):
  row.update(extrude_sides=0,extrude_radius=0.,end_effector=0.,twist_relax=0.,torsion_spring=0.,drag=.40,
   goal_strength=1. if i==0 else (.28 if i==1 else .20),goal_damping=0.,allow_rotation=i>0,
   simulate=i>0,lock_translation=i==0,stretch_spring=1.,bend_spring=.25)
 for k,v in rows[0].items():n['chain']['attrs'].setdefault(k,{'display':k,'show':True,'default':v})
def spring(name,a,b,low=.96,high=1.04,stiffness=.85):
 length=math.dist(points[a],points[b])*39.37007874
 node={'_class':'ClothSpring','name':name,'cloth_node_0':a,'cloth_node_1':b,'stiffness':stiffness,'enable_advanced_parameters':True,'is_length_explicit':True,'min_length':length*low,'max_length':length*high}
 new_springs.append(node);return node
# Replace the older loose width-only coupling with a complete two-column panel:
# width, longitudinal and diagonal links retain its cross-section and area.
soft['children'][:]=[n for n in soft['children'] if not n.get('name','').startswith('sleeve_width_')]
for side in ('L','R'):
 cols=[[f'iv_cloth_sleeve_{side}_{col}_{i}' for i in range(3)] for col in (0,1)]
 for i in (1,2):spring(f'cuff_width_{side}_{i}',cols[0][i],cols[1][i])
 for col in (0,1):
  for i in (0,1):spring(f'cuff_edge_{side}_{col}_{i}',cols[col][i],cols[col][i+1],.97,1.03)
  spring(f'cuff_span_{side}_{col}',cols[col][0],cols[col][2],.88,1.04,.65)
 for i in (0,1):
  spring(f'cuff_diagonal_{side}_{i}_a',cols[0][i],cols[1][i+1],.94,1.06)
  spring(f'cuff_diagonal_{side}_{i}_b',cols[1][i],cols[0][i+1],.94,1.06)
 for col in (0,1):
  for i in (1,2):
   name=cols[col][i];neighbor=cols[col][i+1 if i==1 else i-1];opposite=cols[1-col][i]
   # Both edges derive their frame from the actual hanging panel, rather
   # than from independent triangular tubes free to roll inside a cuff.
   node={'_class':'ClothNode','name':'cuff_panel_frame_'+name,'cloth_node_root_bone':name,
    'origin':[0.,0.,0.],'angles':[0.,0.,0.],'transform_alignment':3,
    'node_base_x0':name,'node_base_x1':neighbor,'node_base_y0':name,'node_base_y1':opposite,
    'allow_rotation':True,'is_static_node':False,'goal_strength':.28 if i==1 else .20,'goal_damping':0.,
    'gravity_z':1.,'mass':1.,'has_world_collision':False,'collision_radius':.30}
   frames.append(node)
cloth.extend(frames);soft['children'].extend(new_springs)
next(n for n in nodes if n['_class']=='RenderMeshList')['children'][-1]['filename']=plan['native_case_dmx']
out=text.splitlines()[0]+'\n'+serialize(doc)+'\n';out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out);(CONTENT/plan['hero_model']).write_text(out)
loose_text=(Path(old['content'])/old['loose_book_model']).read_text();loose=parse_kv3(loose_text)
next(n for n in loose['rootNode']['children'] if n['_class']=='RenderMeshList')['children'][0]['filename']=plan['loose_book_dmx']
(CONTENT/plan['loose_book_model']).write_text(loose_text.splitlines()[0]+'\n'+serialize(loose)+'\n')
jobs=[('leather','models/invoker_rem/case_straps22.vmat',False),('buckles','models/invoker_rem/case_buckles22.vmat',False),('loose_book',plan['loose_book_model'],True),('hero',plan['hero_model'],True)]
for label,path,shallow in jobs:
 log=ROOT/f'reports/v22_compile_{label}.log'
 with log.open('w') as f:run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(CONTENT/path),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow' if shallow else '-f'],stdout=f,stderr=subprocess.STDOUT)
 msg=log.read_text(errors='replace');assert run.returncode==0 and '0 failed' in msg and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',msg,re.I),(label,str(log));assert (GAME/(path+'_c')).exists()
 print('COMPILED',label,flush=True)
physics=read(GAME/(plan['hero_model']+'_c'),'PHYS')
# Removing the generated tubes also removes their masses. Match each new
# sleeve station to the previous center plus its generated support masses,
# rather than inadvertently making the hanging fabric several times lighter.
baseline=read(ROOT/'staging/v21_compiled'/(plan['hero_model']+'_c'),'PHYS')['m_pFeModel']
expected={}
for node in frames:
 name=node['cloth_node_root_bone'];mass=sum(1./baseline['m_NodeInvMasses'][i] for i,n in enumerate(baseline['m_CtrlName']) if (n==name or n.startswith('$cc'+name+'_')) and baseline['m_NodeInvMasses'][i]>0)
 assert mass>0;expected[name]=1./mass
for attempt in range(14):
 fe=physics['m_pFeModel'];actual={name:fe['m_NodeInvMasses'][fe['m_CtrlName'].index(name)] for name in expected}
 error=max(abs(actual[n]/expected[n]-1.) for n in expected)
 if error<.0075:break
 # This toolchain takes station density from the ClothChain joint paint;
 # a duplicate ClothNode's mass field does not override that paint.
 for chain in cloth:
  if chain.get('_class')!='ClothChain' or not chain.get('name','').startswith('persona_sleeve_'):continue
  for row in chain['chain']['joints']:
   name=row['joint_name']
   if name in expected:row['mass']*=math.sqrt(actual[name]/expected[name])
 out=text.splitlines()[0]+'\n'+serialize(doc)+'\n';out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out);(CONTENT/plan['hero_model']).write_text(out)
 log=ROOT/f'reports/v22_compile_sleeve_mass_{attempt}.log'
 with log.open('w') as f:run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(CONTENT/plan['hero_model']),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow'],stdout=f,stderr=subprocess.STDOUT)
 msg=log.read_text(errors='replace');assert run.returncode==0 and '0 failed' in msg and 'RESOURCE COMPILE ERROR' not in msg
 physics=read(GAME/(plan['hero_model']+'_c'),'PHYS')
else:raise AssertionError(('Sleeve mass calibration failed',expected,actual))
data=read(GAME/(plan['hero_model']+'_c'),'DATA');(ROOT/'reports/v22_model.json').write_text(json.dumps(data,indent=2));(ROOT/'reports/v22_physics.json').write_text(json.dumps(physics,indent=2))
(ROOT/'assets/v22_reference/pre_fx_hero.vmdl').write_text((CONTENT/plan['hero_model']).read_text())
(ROOT/'config/v22_sleeve_panels.json').write_text(json.dumps({'new_frames':frames,'new_springs':new_springs,'independent_sleeve_tube_extrusion_removed':True,'original_sleeve_weights_and_geometry_preserved':True,'neck_and_other_garment_sources_preserved':True,'effective_station_mass_preserved':True,'mass_calibration_max_relative_error':error,'expected_inverse_masses':expected,'actual_inverse_masses':actual},indent=2))
print('PREPARED',len(frames),'shared-panel sleeve frames and',len(new_springs),'panel links; nodes',physics['m_pFeModel']['m_nNodeCount'])
