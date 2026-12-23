"""Replace the old imported dragon rope with native volumetric cloth, and stabilize cuffs."""
import copy,importlib.util,json,math,re,shutil,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from inspect_secondary_motion import read
SDK=ROOT.parent/'tools/Reduced_CSDK_13';MODEL='models/heroes_wip/familiar/familiar_wip.vmdl'
BASE=SDK/'content/citadel_addons/invoker_rem_drape14'
CONTENT=SDK/'content/citadel_addons/invoker_rem_native15';GAME=SDK/'game/citadel_addons/invoker_rem_native15'
if not CONTENT.exists():shutil.copytree(BASE,CONTENT)
for file in (ROOT/'staging/v14_compiled').rglob('*_c'):
    target=GAME/file.relative_to(ROOT/'staging/v14_compiled');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
shutil.copy2(ROOT/'staging/v15_sources/models/invoker_rem/invoker_rem_body.dmx',CONTENT/'models/invoker_rem/invoker_rem_body.dmx')
text=(BASE/MODEL).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children']
tail=json.loads((ROOT/'config/v15_native_tail.json').read_text());order=tail['render_chain'];render=set(order)
spec=importlib.util.spec_from_file_location('dmx_native15',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py')
dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
data=dm.load(str(CONTENT/'models/invoker_rem/invoker_rem_body.dmx'));joints={e.name:e for e in data.elements if e.type=='DmeJoint'}
def euler(q):
    x,y,z,w=q;return [math.degrees(math.asin(max(-1,min(1,-2*(x*z-y*w))))),
        math.degrees(math.atan2(2*(x*y+z*w),1-2*(y*y+z*z))),math.degrees(math.atan2(2*(y*z+x*w),1-2*(x*x+y*y)))]
skeleton=next(n for n in nodes if n['_class']=='Skeleton')
original={n['name']:copy.deepcopy(n) for n in walk(skeleton) if n.get('_class')=='Bone' and n.get('name') in render}
assert set(original)==render
def strip(node):
    if 'children' not in node:return
    node['children']=[n for n in node['children'] if n.get('name') not in render]
    for n in node['children']:strip(n)
strip(skeleton)
hand=next(n for n in walk(skeleton) if n.get('_class')=='Bone' and n.get('name')=='hand_L')
parent=hand
for name in order:
    node=original[name];node['children']=[];tr=joints[name]['transform']
    node['origin']=list(tr['position']);node['angles']=euler(tr['orientation']);parent.setdefault('children',[]).append(node);parent=node
soft=next(n for n in nodes if n['_class']=='Softbody')
folder=next(n for n in soft['children'] if n['_class']=='Folder' and n.get('name')=='cloth');cloth=folder['children']
removed=[n for n in cloth if n['_class']=='ImportedCloth' or (n['_class']=='ClothNode' and n.get('cloth_node_root_bone','').startswith(('iv_tail_','iv_drag_body')))]
assert sum(n['_class']=='ImportedCloth' for n in removed)==1
cloth[:]=[n for n in cloth if n not in removed]
sleeve_roots=[]
for n in cloth:
    if n['_class']!='ClothChain' or not n['name'].startswith('persona_sleeve'):continue
    for i,row in enumerate(n['chain']['joints']):
        row.update(allow_rotation=False if i==0 else True,twist_relax=0.,torsion_spring=.35,drag=.30,
                   goal_strength=1. if i==0 else [.18,.12][i-1],goal_damping=0. if i==0 else .001,
                   end_effector=.75 if i==2 else 0.)
        if i==0:sleeve_roots.append(row['joint_name'])
    for k,v in n['chain']['joints'][0].items():n['chain']['attrs'].setdefault(k,{'display':k,'show':True,'default':v})
for n in soft['children']:
    if n['_class']=='ClothSpring' and n.get('name','').startswith('sleeve_width'):
        middle=(n['min_length']/.85+n['max_length']/1.10)/2
        n.update(min_length=middle*.92,max_length=middle*1.08,stiffness=.65)
template=copy.deepcopy(next(n for n in cloth if n['_class']=='ClothChain'))
rows=[]
for i,name in enumerate(order):
    t=i/(len(order)-1);radius_m=.025+.045*t
    row={'joint_name':name,'joint_parent':order[i-1] if i else '',
        'simulate':i>0,'allow_rotation':False if i==0 else True,'lock_translation':True,
        'goal_strength':1. if i==0 else .20-.12*t,'goal_damping':0.,'gravity_z':1.,'drag':.25,
        'mass':8. if i==40 else 1.,'collision_radius':(0.127 if i==40 else radius_m*.7)*39.37007874,
        'world_collision':True,'stretch_spring':1.,'bend_spring':.65,'torsion_spring':.8,
        'child_sibling_spring':0.,'twist_relax':0.,'extrude_sides':3,
        'extrude_radius':max(.5,min(1.4,radius_m*.5*39.37007874)),
        'stray_radius':0.,'stiff_hinge':.12,'stiff_hinge_angle':15.,'extra_iterations':0,
        'collision_layer_0':True,'collision_layer_1':i<32,'collision_layer_2':True,'collision_layer_3':True,
        'end_effector':6.0 if i==40 else 0.}
    rows.append(row)
attrs=copy.deepcopy(template['chain']['attrs'])
for k,v in rows[0].items():attrs.setdefault(k,{'display':k,'show':True,'default':v})
cloth.append({'_class':'ClothChain','name':'dragon_native_volumetric_tail','root_bone':order[0],
              'chain':{'joints':rows,'attrs':attrs,'selection':[],'version':2}})
# A sparse, non-neighbor separation cluster avoids recreating the old dense brace network.
stations=[order[i] for i in (0,8,16,24,32)]
cluster_rows=[{'joint_name':n,'collision_radius':.55,'stray_radius':40.,'stiffness':.7} for n in stations]
cluster_attrs={k:{'display':k,'show':True,'default':v} for k,v in cluster_rows[0].items()}
soft['children'].append({'_class':'ClothSelfCollisionCluster','name':'dragon_tail_core_separation','algorithm':0,
                         'chain':{'joints':cluster_rows,'attrs':cluster_attrs,'selection':[],'version':0}})
# Native collider attached to the dragon's moving body; tail nodes can contact its core.
cloth.append({'_class':'ClothShapeCapsule','name':'dragon_body_core','parent_bone':order[-1],
    'point0':[0.,0.,0.],'point1':[6.,0.,0.],'radius0':2.5,'radius1':3.5,
    'cloth_collision_layer0':False,'cloth_collision_layer1':True,'cloth_collision_layer2':False,'cloth_collision_layer3':False,
    'inverted_collision':False,'planarize':False,'bounciness':0.})
out=text.splitlines()[0]+'\n'+serialize(doc)+'\n';out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out)
(CONTENT/MODEL).write_text(out)
log=ROOT/'reports/v15_native_model_compile.log'
with log.open('w') as f:
    run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(CONTENT/MODEL),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow'],stdout=f,stderr=subprocess.STDOUT)
assert run.returncode==0 and not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation',log.read_text(),re.I),str(log)
model=read(GAME/(MODEL+'_c'),'DATA');physics=read(GAME/(MODEL+'_c'),'PHYS');fe=physics['m_pFeModel'];names=fe['m_CtrlName']
(ROOT/'reports/v15_model.json').write_text(json.dumps(model,indent=2));(ROOT/'reports/v15_physics.json').write_text(json.dumps(physics,indent=2))
locks={names[r['nCtrlChild']]:names[r['nCtrlParent']] for r in fe['m_LockToParent']}
report={'content':str(CONTENT),'game':str(GAME),'reference':tail['physics_reference'],
        'removed_imported_cloth':True,'native_tail_chain':order,'translation_locked_tail_controls':{n:locks.get(n) for n in order},
        'sleeve_rotation_locked_roots':sleeve_roots,'self_separation_stations':stations,
        'physics_summary':{k:len(v) if isinstance(v,list) else v for k,v in fe.items() if k in ('m_nNodeCount','m_nStaticNodes','m_NodeBases','m_CtrlOffsets','m_Rods','m_LockToParent','m_TaperedCapsuleRigids')}}
(ROOT/'reports/v15_native_preparation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
