"""Stage only the dependency closure of the compiled body for a private test."""
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SDK=Path(r'C:\dev\tools\Reduced_CSDK_13')
ADDON=SDK/'game/citadel_addons/invoker_rem'
LIVE=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
runtime='--runtime' in sys.argv
runtime_overrides={'models/heroes_wip/familiar/familiar.vnmskel_c'} if runtime else set()
helper_rows=json.loads((ROOT/'config/runtime_helper.json').read_text()) if runtime and (ROOT/'config/runtime_helper.json').exists() else []
runtime_overrides.update(row['override'] for row in helper_rows)

def base_resources():
    with LIVE.open('rb') as stream:
        magic,version,length=struct.unpack('<III',stream.read(12))
        assert magic==0x55aa1234 and version in (1,2)
        if version==2:stream.read(16)
        tree=stream.read(length)
    index=0
    def string():
        nonlocal index
        end=tree.index(0,index)
        value=tree[index:end].decode('utf-8')
        index=end+1
        return value
    result=set()
    while True:
        extension=string()
        if not extension:break
        while True:
            folder=string()
            if not folder:break
            while True:
                stem=string()
                if not stem:break
                _,preload,_,_,_,terminator=struct.unpack_from('<IHHIIH',tree,index)
                assert terminator==0xffff
                index+=18+preload
                result.add(((folder+'/' if folder!=' ' else '')+stem+'.'+extension).lower())
    return result

base=base_resources()
model='models/heroes_wip/familiar/familiar_wip.vmdl_c'
queue=[model]
queue.extend(row['override'] for row in helper_rows)
icon_rows=json.loads((ROOT/'config/runtime_icons.json').read_text()) if runtime and (ROOT/'config/runtime_icons.json').exists() else []
for row in icon_rows:
    shutil.copy2(ADDON/row['compiled_source'],ADDON/row['override'])
    queue.append(row['override'])
custom=set()
stock=set()
missing=set()
while queue:
    name=queue.pop()
    if name in custom:continue
    source=ADDON/name
    if not source.is_file():missing.add(name);continue
    custom.add(name)
    run=subprocess.run([str(CLI),'-i',str(source)],capture_output=True,text=True,encoding='utf-8',errors='replace',check=True)
    dependencies=re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',run.stdout,re.MULTILINE)
    for dependency in dependencies:
        path=dependency+'_c'
        own=dependency.startswith(('models/invoker_rem/','materials/models/invoker_rem/','animgraphs/invoker_rem/','models/heroes_wip/familiar/familiar_wip/')) or path in runtime_overrides
        if path.lower() in base and not own:stock.add(path)
        elif (ADDON/path).is_file():queue.append(path)
        else:missing.add(path)
assert not missing,sorted(missing)
destination=ROOT/('staging/runtime_compiled' if runtime else 'staging/compiled')
if destination.exists():
    for old in destination.rglob('*_c'):
        if old.is_file() and old.relative_to(destination).as_posix() not in custom:
            assert old.resolve().is_relative_to(destination.resolve())
            old.unlink()
for name in sorted(custom):
    target=destination/name
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(ADDON/name,target)
result={'status':'Private body compile-test only; not the complete mod or a public release.',
        'compiled_resources':sorted(custom),'stock_dependencies_verified_in_live_vpk':sorted(stock),
        'missing_dependencies':sorted(missing),'game_tested':False,
        'included':'Persona body/clothing/hair and dragon mesh, translated PBR materials, closed-mouth mesh basis, retained stock Rem graph references.',
        'not_included':['Orb models are not attached in this test build.','Authored body clips and facial event tracks are not routed into the stock graph.',
                        'Blender idle pose/neck cap are not yet active in the live stock graph.','Ragdoll joint restoration and game validation remain.']}
if runtime:
    result.update(status='Runtime integration candidate for private sandbox testing.',
                  included='Persona with empty claw, Lil Helper orb cluster, corrected masked gameplay/UI overlays, planted-foot clips, Tornado second jump, six run/seven ranged choices, facial channels, garment cloth, living dragon with shorter round tail and fixed-length skin chain, drag collision guards, six UI textures and restored ragdoll joints.',
                  not_included=['Actual in-game behavior is not yet observed.','Stock traversal/melee clips can still extend the neck; test transitions.','Projectile particle replacement is not included.','Ragdoll and camera behavior require sandbox verification.'])
    if (ROOT/'config/runtime_recovery.json').exists():
        result['status']='Movement recovery candidate; compiled/offline verified, live retest required.'
        result['included']='Persona and dragon geometry/physics from test.6; six run/seven ranged variants and second-jump spin; only bounded dragon/claw supplemental states; empty claw and Lil Helper orbs; current camera interface and tagged sound metadata recovered from installed game.'
        result['not_included'].append('Separate contextual facial overlay suspended during movement diagnosis; per-action facial tracks retained.')
(ROOT/('reports/runtime_candidate.json' if runtime else 'reports/compiled_candidate.json')).write_text(json.dumps(result,indent=2))
print('STAGED',len(custom),'compiled resources;',len(stock),'stock references found in the live game; no missing dependencies.')
