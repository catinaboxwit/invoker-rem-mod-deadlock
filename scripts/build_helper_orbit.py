"""Build test.11: preserve test.10, replace the summoned helper's row with an orbit."""
import ast, hashlib, json, math, re, shutil, struct, subprocess, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runtime_common import ROOT, parse_kv3, serialize
from package_dmm import pack

SDK = ROOT.parent/'tools/Reduced_CSDK_13'
CLI = ROOT/'tools/cli/Source2Viewer-CLI.exe'
CONTENT = SDK/'content/citadel_addons/invoker_rem_orbit'
GAME = SDK/'game/citadel_addons/invoker_rem_orbit'
BASE = ROOT/'staging/v10_compiled'
PAYLOAD = ROOT/'staging/v11_compiled'
VERSION = '0.1.0-runtime-test.11'
NPC = 'models/abilities/familiar/familiar_helper_npc.vmdl'
AMBIENT = 'particles/abilities/familiar/familiar_sprite_ambient.vpcf'
geometry = json.loads((ROOT/'reports/helper_orbit_geometry.json').read_text())
MODEL_HEADER = (ROOT/'staging/content'/NPC).read_text().splitlines()[0]
# Use the original Dota particle format: the compiler upgrades its legacy CP/vector fields.
PARTICLE_HEADER = (ROOT/'assets/rem/helper/orbit_reference/particles/units/heroes/hero_invoker_kid/invoker_kid_quas_orb_model.vpcf').read_text().splitlines()[0]

def write(path, data, header):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = serialize(data)
    # Resource handles must retain their KV3 type, not become ordinary strings.
    text = re.sub(r'"RES:([^"\n]+)"', r'resource:"\1"', text)
    path.write_text(header+'\n'+text+'\n')

def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)

for file in BASE.rglob('*_c'):
    copy(file, GAME/file.relative_to(BASE))
for file in (ROOT/'staging/content/models/abilities/familiar').glob('*.dmx'):
    copy(file, CONTENT/'models/abilities/familiar'/file.name)
copy(ROOT/'staging/content/models/invoker_rem/helper_npc_orbs.dmx', CONTENT/'models/invoker_rem/helper_npc_orbs.dmx')
# Source texture/material dependencies; compiled material bytes are kept from test.10.
for file in (ROOT/'staging/content/models/invoker_rem').glob('invoker_sprite_*.vmat'):
    copy(file, CONTENT/'models/invoker_rem'/file.name)
shutil.copytree(ROOT/'staging/content/materials/models/invoker_rem', CONTENT/'materials/models/invoker_rem', dirs_exist_ok=True)

doc = parse_kv3((ROOT/'staging/content'/NPC).read_text())
nodes = doc['rootNode']['children']
nodes[:] = [n for n in nodes if n['_class'] != 'BodyGroupList']
nodes.append({'_class':'BodyGroupList', 'children':[{'_class':'BodyGroup', 'name':'orbit_particle_geometry', 'children':[
    {'_class':'BodyGroupChoice','name':'orbit','meshes':[]},
    {'_class':'BodyGroupChoice','name':'legacy_row','meshes':['orb_cluster']}]}]})
gd = next(n for n in nodes if n['_class']=='GameDataList')['children']
gd[:] = [n for n in gd if n.get('game_class')!='particle_cfg']
original = parse_kv3((ROOT/'assets/rem/helper/npc/familiar_helper_npc.vmdl').read_text())
gd.extend(n for node in original['rootNode']['children'] if node['_class']=='GameDataList'
          for n in node['children'] if n.get('game_class')=='particle_cfg')
write(CONTENT/NPC,doc,MODEL_HEADER)

parent = parse_kv3((ROOT/'assets/rem/helper/orbit_reference'/AMBIENT).read_text())
parent.pop('m_PreEmissionOperators',None)
parent['m_Children'] = [{'m_ChildRef':'RES:particles/invoker_rem/orbit_'+name+'.vpcf'} for name in ('quas','wex','exort')]
write(CONTENT/AMBIENT,parent,PARTICLE_HEADER)
for i,name in enumerate(('quas','wex','exort')):
    model = f'models/invoker_rem/orbit/orb_{name}'
    copy(ROOT/'staging/orbit_sources'/(model+'.dmx'),CONTENT/(model+'.dmx'))
    write(CONTENT/(model+'.vmdl'),{'rootNode':{'_class':'RootNode','children':[
        {'_class':'BoneMarkupList','children':[],'bone_cull_type':'None'},
        {'_class':'RenderMeshList','children':[{'_class':'RenderMeshFile','name':name,'filename':model+'.dmx'}]}]}},MODEL_HEADER)
    theta = i*2*math.pi/3
    offset = [geometry['radius_m']*39.37007874015748*math.cos(theta),
              geometry['radius_m']*39.37007874015748*math.sin(theta),0.0]
    particle = {'_class':'CParticleSystemDefinition','m_nBehaviorVersion':12,'m_nMaxParticles':1,
        'm_flConstantRadius':1.0,'m_BoundingBoxMin':[-32.,-32.,-32.],'m_BoundingBoxMax':[32.,32.,32.],
        'm_Emitters':[{'_class':'C_OP_InstantaneousEmitter','m_nParticlesToEmit':{'m_nType':'PF_TYPE_LITERAL','m_flLiteralValue':1.}}],
        'm_Initializers':[{'_class':'C_INIT_CreateWithinBox','m_vecMin':offset,'m_vecMax':offset,'m_bLocalSpace':False,'m_nControlPointNumber':0}],
        'm_Operators':[
            {'_class':'C_OP_PositionLock','m_nControlPointNumber':0,'m_bLockRot':False},
            {'_class':'C_OP_MovementRotateParticleAroundAxis','m_nCP':0,'m_vecRotAxis':[0.,0.,1.],
             'm_flRotRate':geometry['angular_speed_degrees'],'m_bLocalSpace':False},
            {'_class':'C_OP_EndCapTimedDecay'}],
        'm_Renderers':[{'_class':'C_OP_RenderModels','m_ModelList':[{'m_model':'RES:'+model+'.vmdl'}],
                        'm_bIgnoreRadius':True,'m_bAnimated':False,'m_bOverrideTranslucentMaterials':False}],
        'm_controlPointConfigurations':[{'m_name':'preview'}]}
    write(CONTENT/f'particles/invoker_rem/orbit_{name}.vpcf',particle,PARTICLE_HEADER)

def compile_step(label,path,shallow=False):
    log = ROOT/f'reports/orbit_{label}_compile.log'
    args = [str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(path),'-game',str(SDK/'game/citadel'),'-nop4']
    if shallow: args.append('-fshallow')
    with log.open('w') as stream: run = subprocess.run(args,stdout=stream,stderr=subprocess.STDOUT)
    assert run.returncode==0 and not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation|loses value information',log.read_text(),re.I),str(log)
    print('COMPILED',label,flush=True)

compile_step('models',CONTENT/'models/invoker_rem/orbit/*.vmdl',True)
compile_step('particles',CONTENT/'particles/invoker_rem/*.vpcf')
compile_step('ambient',CONTENT/AMBIENT)
compile_step('npc',CONTENT/NPC,True)
owned = {file.relative_to(BASE).as_posix() for file in BASE.rglob('*_c')}
changes = {NPC+'_c',AMBIENT+'_c'} | {f'models/invoker_rem/orbit/orb_{n}.vmdl_c' for n in ('quas','wex','exort')} | {f'particles/invoker_rem/orbit_{n}.vpcf_c' for n in ('quas','wex','exort')}
for file in sorted(owned|changes): copy((GAME if file in changes else BASE)/file,PAYLOAD/file)
for file in owned-{NPC+'_c'}: assert (PAYLOAD/file).read_bytes()==(BASE/file).read_bytes(),file

def data(path,block='DATA'):
    raw = subprocess.check_output([str(CLI),'-i',str(path),'-b',block],encoding='utf-8').split(f'--- Data for block "{block}" ---')[1]
    raw = re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),raw,flags=re.S)
    return parse_kv3(raw)

npc = data(PAYLOAD/(NPC+'_c'))
metadata = parse_kv3(npc['m_modelInfo']['m_keyValueText'])
assert 'particle_cfg_list' in metadata,metadata.keys()
assert AMBIENT in json.dumps(metadata['particle_cfg_list'])
assert not any(npc['m_nDefaultMeshGroupMask'] & mask for mask in npc['m_refMeshGroupMasks'])
assert npc['m_animGraph2Refs'] and npc['m_vecNmSkeletonRefs']
compiled_orbits = []
for i,name in enumerate(('quas','wex','exort')):
    p = data(PAYLOAD/f'particles/invoker_rem/orbit_{name}.vpcf_c')
    assert p['m_nMaxParticles']==1
    assert [x['_class'] for x in p['m_Operators']][:2]==['C_OP_PositionLock','C_OP_MovementRotateParticleAroundAxis']
    rate = p['m_Operators'][1]['m_flRotRate']
    assert abs(rate-geometry['angular_speed_degrees'])<1e-5
    initializer = p['m_Initializers'][0]
    assert initializer['m_vecMin']==initializer['m_vecMax']
    offset = [x/39.37007874015748 for x in initializer['m_vecMin']]
    assert abs(math.hypot(*offset[:2])-geometry['radius_m'])<1e-6 and abs(offset[2])<1e-6
    expected_phase = i*2*math.pi/3
    assert math.dist(offset,[geometry['radius_m']*math.cos(expected_phase),geometry['radius_m']*math.sin(expected_phase),0])<1e-6
    compiled_orbits.append({'orb':name,'offset_m':offset,'degrees_per_second':rate})
assert {n['m_ChildRef'] for n in data(PAYLOAD/(AMBIENT+'_c'))['m_Children']}=={f'particles/invoker_rem/orbit_{n}.vpcf' for n in ('quas','wex','exort')}

tree = ast.parse((ROOT/'scripts/stage_compiled_candidate.py').read_text())
fn = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='base_resources')
scope = {'LIVE':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),'struct':struct}
exec(compile(ast.Module(body=[fn],type_ignores=[]),'index','exec'),scope)
stock = scope['base_resources']()
def refs(file):
    raw = subprocess.check_output([str(CLI),'-i',str(PAYLOAD/file)],encoding='utf-8')
    return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
with ThreadPoolExecutor(max_workers=4) as pool: dependencies = list(pool.map(refs,sorted(owned|changes)))
missing = {d+'_c' for row in dependencies for d in row if d+'_c' not in owned|changes and (d+'_c').lower() not in stock}
assert not missing,missing
vpk = ROOT/'dist'/('young_invoker_rem_'+VERSION+'.vpk')
resources = pack(PAYLOAD,vpk)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z: z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:
    assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
verify = subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf-8')
assert 'Success.' in verify
(ROOT/'reports/orbit_vpk_verify.log').write_text(verify)
report = {'version':VERSION,'passed':True,'geometry':geometry,'resources':resources,
          'compiled_orbits':compiled_orbits,'legacy_row_default_hidden':True,
          'changed_existing_resources':[NPC+'_c'],'new_resources':sorted(changes-{NPC+'_c'}),
          'test10_other_resources_byte_identical':True,'missing_dependencies':[],
          'attached_helper_remains_hidden':True,'hero_select_unchanged':True,
          'live_game_tested':False,'published':False,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest()}
vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
(ROOT/'reports/helper_orbit_package_audit.json').write_text(json.dumps(report,indent=2))
print('PACKAGED',vpk.with_suffix('.zip'),len(resources),'resources',flush=True)
