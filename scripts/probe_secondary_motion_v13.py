"""Compile isolated secondary-motion probes; never installs into the game."""
import copy,json,re,shutil,subprocess,sys
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from inspect_secondary_motion import read
SDK=ROOT.parent/'tools/Reduced_CSDK_13'
MODEL='models/heroes_wip/familiar/familiar_wip.vmdl'
BASE=SDK/'content/citadel_addons/invoker_rem_probe_stock_motion'
mode=sys.argv[1] if len(sys.argv)>1 else 'root'
addon='invoker_rem_physics13_'+mode
content=SDK/'content/citadel_addons'/addon;game=SDK/'game/citadel_addons'/addon
if not content.exists():shutil.copytree(BASE,content,ignore=shutil.ignore_patterns('*.vnmgraph','*.vnmclip','*.vnmskel'))
for file in (ROOT/'staging/v12_compiled').rglob('*_c'):
    dest=game/file.relative_to(ROOT/'staging/v12_compiled');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,dest)
text=(BASE/MODEL).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children']
cloth_types={'ClothParams','ClothChain','ClothNode','ClothShapeCapsule','ImportedCloth'}
cloth=[n for n in nodes if n['_class'] in cloth_types]
nodes[:]=[n for n in nodes if n['_class'] not in cloth_types]
for node in cloth:
    if node['_class']=='ClothChain':
        rows=node['chain']['joints']
        for i,row in enumerate(rows):
            row.update(extrude_sides=3,extrude_radius=.45,goal_strength=1. if i==0 else [.32,.20,.12][i-1],
                       goal_damping=0.,drag=.12,stray_radius=[0.,2.,4.,5.][i],twist_relax=.25,
                       bend_spring=.35,stretch_spring=1.,lock_translation=i==0)
        attrs=node['chain']['attrs']
        for key,value in rows[0].items():
            attrs.setdefault(key,{'display':key,'show':True,'default':value})

# An explicit two-axis basis connects simulated driver positions to their rotations.
# The old model had no NodeBases at all, yet the visible dragon read driver rotations.
dragon=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
drivers=dragon['bones']+[p['name'] for p in dragon['body_probes']]
calibration_file=ROOT/'config/v13_dragon_frame_masses.json'
calibration=json.loads(calibration_file.read_text()) if calibration_file.exists() else {}
frame_nodes=[]
for i,name in enumerate(drivers):
    if i==0:continue
    x1=drivers[i+1] if i<4 else ('iv_drag_body_front' if i==4 else ('iv_drag_tail0' if i==5 else 'iv_drag_body_front'))
    frame={'_class':'ClothNode','name':'frame_'+name,'cloth_node_root_bone':name,
                  'origin':[0.,0.,0.],'angles':[0.,0.,0.],'transform_alignment':3,
                  'node_base_x1':x1,'node_base_y1':name+'_side','node_base_x0':'','node_base_y0':'',
                  'allow_rotation':True,'is_static_node':False,'goal_strength':0.,'goal_damping':0.,
                  'gravity_z':1.,'mass':10. if i==4 else (8. if i>=5 else [1.,1.,1.5,2.][i]),
                  'has_world_collision':True,
                  'collision_radius':(dragon.get('tail_collision_radii_m',[.018,.024,.028,.032,.015])[i] if i<5 else .012)*39.37007874}
    if name in calibration:frame['mass']=calibration[name]
    frame_nodes.append(frame);cloth.append(frame)
if mode=='canonical':
    params=[n for n in cloth if n['_class']=='ClothParams']
    rest=[n for n in cloth if n['_class']!='ClothParams']
    nodes.append({'_class':'Softbody','children':params+[{'_class':'Folder','name':'cloth','children':rest}]})
else:nodes.extend(cloth)
log=ROOT/f'reports/v13_physics_{mode}_compile.log'
# ClothNode's mass is a volume multiplier, while ImportedCloth stores absolute
# mass. Preserve the original dragon's inverse masses when adding its frames.
old=read(ROOT/'staging/v12_compiled'/(MODEL+'_c'),'PHYS')['m_pFeModel']
expected={name:old['m_NodeInvMasses'][old['m_CtrlName'].index(name)] for name in drivers[1:]}
for attempt in range(5):
    out=text.splitlines()[0]+'\n'+serialize(doc)+'\n'
    out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out)
    (content/MODEL).write_text(out)
    with log.open('w') as f:
        run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(content/MODEL),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow'],stdout=f,stderr=subprocess.STDOUT)
    assert run.returncode==0 and not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation',log.read_text(),re.I),str(log)
    p=read(game/(MODEL+'_c'),'PHYS');fe=p.get('m_pFeModel')
    actual={name:fe['m_NodeInvMasses'][fe['m_CtrlName'].index(name)] for name in expected}
    error=max(abs(actual[name]/expected[name]-1) for name in expected)
    if mode!='canonical' or error<.005:break
    for frame in frame_nodes:
        name=frame['cloth_node_root_bone'];frame['mass']*=actual[name]/expected[name]
else:raise AssertionError(('Dragon mass calibration did not converge',actual,expected))
if mode=='canonical':
    calibration_file.write_text(json.dumps({f['cloth_node_root_bone']:f['mass'] for f in frame_nodes},indent=2))
    (ROOT/'reports/v13_dragon_mass_calibration.json').write_text(json.dumps({'passed':True,'attempts':attempt+1,'expected_inverse_masses':expected,'compiled_inverse_masses':actual,'maximum_relative_error':error},indent=2))
d=read(game/(MODEL+'_c'),'DATA')
(ROOT/f'reports/v13_physics_{mode}.json').write_text(json.dumps(p,indent=2))
(ROOT/f'reports/v13_model_{mode}.json').write_text(json.dumps(d,indent=2))
print(json.dumps({'mode':mode,'content':str(content),'cloth':None if not fe else {k:(len(v) if isinstance(v,list) else v) for k,v in fe.items() if k in ('m_nNodeCount','m_nStaticNodes','m_NodeBases','m_CtrlOffsets','m_CtrlOsOffsets','m_Ropes','m_Rods','m_nExtraIterations','m_flDefaultVelAirDrag','m_nExtraGoalIterations')}},indent=2))
