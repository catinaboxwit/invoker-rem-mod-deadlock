"""Use original sleeve weights and bind the existing round dragon tail directly to cloth."""
import copy,importlib.util,json,math,re,shutil,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from inspect_secondary_motion import read
SDK=ROOT.parent/'tools/Reduced_CSDK_13'
MODEL='models/heroes_wip/familiar/familiar_wip.vmdl'
BASE=SDK/'content/citadel_addons/invoker_rem_physics13_canonical'
CONTENT=SDK/'content/citadel_addons/invoker_rem_drape14'
GAME=SDK/'game/citadel_addons/invoker_rem_drape14'
if not CONTENT.exists():shutil.copytree(BASE,CONTENT)
for file in (ROOT/'staging/v13_compiled').rglob('*_c'):
    out=GAME/file.relative_to(ROOT/'staging/v13_compiled');out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,out)
shutil.copy2(ROOT/'staging/v14_sources/models/invoker_rem/invoker_rem_body.dmx',CONTENT/'models/invoker_rem/invoker_rem_body.dmx')
text=(BASE/MODEL).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children']
sleeves=json.loads((ROOT/'config/v14_sleeve_drape.json').read_text())
dragon=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
render=set(dragon['skin_deform_order']);aliases=dict(zip(dragon['bones'],dragon['skin_bones']))
constraints=next(n for n in nodes if n['_class']=='AnimConstraintList')['children']
removed=[n for n in constraints if any(c.get('_class')=='AnimConstraintSlave' and c.get('parent_bone') in render for c in n.get('children',[]))]
constraints[:]=[n for n in constraints if n not in removed]
assert len(removed)==118

def euler(q):
    x,y,z,w=q
    pitch=math.asin(max(-1,min(1,-2*(x*z-y*w))))
    return [math.degrees(pitch),math.degrees(math.atan2(2*(x*y+z*w),1-2*(y*y+z*z))),
            math.degrees(math.atan2(2*(y*z+x*w),1-2*(x*x+y*y)))]
spec=importlib.util.spec_from_file_location('dmx_v14',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py')
dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
data=dm.load(str(CONTENT/'models/invoker_rem/invoker_rem_body.dmx'))
joints={e.name:e for e in data.elements if e.type=='DmeJoint'}
changed=set(sleeves['changed_bind_bones'])
for n in walk(doc):
    if n.get('_class')=='Bone' and n.get('name') in changed:
        t=joints[n['name']]['transform'];n['origin']=list(t['position']);n['angles']=euler(t['orientation'])

soft=next(n for n in nodes if n['_class']=='Softbody')
folder=next(n for n in soft['children'] if n['_class']=='Folder' and n['name']=='cloth')
cloth=folder['children']
old_sleeves=[n for n in cloth if n['_class']=='ClothChain' and n['name'].startswith('sleeve_')]
assert len(old_sleeves)==8
template=copy.deepcopy(old_sleeves[0])
cloth[:]=[n for n in cloth if n not in old_sleeves]
for chain in sleeves['chains']:
    n=copy.deepcopy(template);n['name']=chain['name'];n['root_bone']=chain['bones'][0]
    rows=[]
    for i,bone in enumerate(chain['bones']):
        row=copy.deepcopy(template['chain']['joints'][min(i,3)])
        row.update(joint_name=bone,joint_parent=chain['bones'][i-1] if i else '',simulate=i>0,
                   lock_translation=i==0,goal_strength=1. if i==0 else 0.,goal_damping=0.,
                   stray_radius=chain['stray_radii_source'][i],bend_spring=.10,twist_relax=.10,
                   extrude_sides=3,extrude_radius=.45,drag=.12,gravity_z=1.)
        rows.append(row)
    n['chain']['joints']=rows;cloth.append(n)
# Loose width links preserve the two original sleeve edges without fixing the drape angle.
for side in ('L','R'):
    a,b=[c for c in sleeves['chains'] if c['name'].startswith('persona_sleeve_'+side)]
    for i in (1,2):
        distance=math.dist(a['points_m'][i],b['points_m'][i])*39.37007874
        soft['children'].append({'_class':'ClothSpring','name':f'sleeve_width_{side}_{i}',
            'cloth_node_0':a['bones'][i],'cloth_node_1':b['bones'][i],'stiffness':.45,
            'enable_advanced_parameters':True,'is_length_explicit':True,'min_length':distance*.85,'max_length':distance*1.10})

imported=next(n for n in cloth if n['_class']=='ImportedCloth')
def rename(value):
    if isinstance(value,dict):return {k:rename(v) for k,v in value.items()}
    if isinstance(value,list):return [rename(v) for v in value]
    if isinstance(value,str):
        if value in aliases:return aliases[value]
        for a,b in aliases.items():
            if value==a+'_side':return b+'_side'
    return value
imported.update(rename(imported))
for frame in cloth:
    if frame['_class']=='ClothNode':frame.update(rename(frame))
phys_nodes=imported['fx']['m_Nodes'];rods=imported['fx']['m_Rods']
by_name={r['m_Name']:i for i,r in enumerate(phys_nodes)}
old=read(ROOT/'staging/v13_compiled'/(MODEL+'_c'),'DATA')['m_modelSkeleton']
def qmul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    return [w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z]
def rotate(q,p):return qmul(qmul(q,list(p)+[0]),[-q[0],-q[1],-q[2],q[3]])[:3]
world={}
for i,name in enumerate(old['m_boneName']):
    parent=old['m_nParent'][i];p=old['m_bonePosParent'][i];q=old['m_boneRotParent'][i]
    if parent>=0:
        pos,rot=world[old['m_boneName'][parent]];p=[a+b for a,b in zip(pos,rotate(rot,p))];q=qmul(rot,q)
    world[name]=(p,q)
for driver,skin in aliases.items():
    assert math.dist(world[skin][0],phys_nodes[by_name[skin]]['m_Transform'][:3])<.002,(driver,skin)
parent_offset=7
helper_reports=[]
for helper in dragon['twist_helpers']:
    name=helper['name'];left,right=helper['left'],helper['right'];p,q=world[name]
    a,b=by_name[left],by_name[right];index=len(phys_nodes)
    assert math.dist(p,[(1-helper['t'])*x+helper['t']*y for x,y in zip(world[left][0],world[right][0])])<.002,name
    phys_nodes.append({'m_Name':name,'m_Transform':p+q,'m_bSimulated':True,'m_bFreeRotation':True,
                       'm_nParent':parent_offset+a,'m_flMass':.1,
                       'm_Integrator':{'flPointDamping':.9,'flAnimationForceAttraction':0.,'flAnimationVertexAttraction':0.,'flGravity':360.}})
    segment=dragon['skin_bones'].index(left)
    for target in (a,b,by_name[left+'_side'],by_name[f'iv_guard_tail_volume_{segment}']):
        distance=math.dist(p,phys_nodes[target]['m_Transform'][:3])
        rods.append({'m_nNodes':[index,target],'m_bExplicitLength':True,'m_flLength':distance,
                     'm_flContractionFactor':1.,'m_flRelaxationFactor':1.})
    cloth.append({'_class':'ClothNode','name':'direct_'+name,'cloth_node_root_bone':name,
        'origin':[0.,0.,0.],'angles':[0.,0.,0.],'is_static_node':False,'allow_rotation':True,
        'transform_alignment':4,'node_base_x0':left,'node_base_x1':right,'node_base_y0':left,'node_base_y1':left+'_side',
        'goal_strength':0.,'goal_damping':0.,'gravity_z':1.,'mass':.1})
    helper_reports.append({'bone':name,'left':left,'right':right,'fraction':helper['t']})
out=text.splitlines()[0]+'\n'+serialize(doc)+'\n'
out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out)
(CONTENT/MODEL).write_text(out)
log=ROOT/'reports/v14_model_compile.log'
with log.open('w') as stream:
    run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(CONTENT/MODEL),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow'],stdout=stream,stderr=subprocess.STDOUT)
assert run.returncode==0 and not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation',log.read_text(),re.I),str(log)
model=read(GAME/(MODEL+'_c'),'DATA');phys=read(GAME/(MODEL+'_c'),'PHYS')
(ROOT/'reports/v14_model.json').write_text(json.dumps(model,indent=2))
(ROOT/'reports/v14_physics.json').write_text(json.dumps(phys,indent=2))
report={'content':str(CONTENT),'game':str(GAME),'removed_indirect_skin_constraints':len(removed),
        'direct_render_controls':dragon['skin_deform_order'],'driver_to_skin_aliases':aliases,
        'rigid_ring_physics_controls':helper_reports,'sleeve_source':sleeves,
        'cloth':{k:len(v) if isinstance(v,list) else v for k,v in phys['m_pFeModel'].items()
                 if k in ('m_nNodeCount','m_nStaticNodes','m_NodeBases','m_CtrlOffsets','m_Rods')}}
(ROOT/'reports/v14_source_preparation.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ('rigid_ring_physics_controls','sleeve_source','direct_render_controls')},indent=2))
