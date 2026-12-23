"""Pack the audited clothing-weight candidate, retaining Build.45's helper fix."""
import hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry

p=json.loads((ROOT/'config/runtime_v57_plan.json').read_text());audit=json.loads((ROOT/'reports/v57_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v57_visual_review.json').read_text());assert audit['passed'] and visual['passed'];base=ROOT/p['base'];payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}==set(audit['changed_resources'])
parse=(ROOT/'reports/v57_full_parse.log').read_text();assert 'Processed 2290 resources:' in parse and not any(t in parse.lower() for t in ('exception','failed to','error:'))
assert all(__import__('hashlib').sha256((payload/n).read_bytes()).hexdigest()==h for n,h in audit['payload_hashes'].items())
assert visual['payload_hashes']==audit['payload_hashes']
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
def refs(blob):
    _,header,version,offset,count=struct.unpack_from('<IHHII',blob);assert header==12;out=[]
    for i in range(count):
        at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',blob,at)
        if tag!=b'RERL':continue
        start=at+4+rel;raw=blob[start:start+size];off,n=struct.unpack_from('<II',raw)
        for j in range(n):
            pos=off+j*16;_,relative=struct.unpack_from('<QI',raw,pos);begin=pos+8+relative;end=raw.index(0,begin);out.append(raw[begin:end].decode())
    return out
missing=sorted({r+'_c' for name in owned for r in refs((payload/name).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v57_review.vpk').read_bytes()
for name in owned:assert read_entry(vpk,index[name])==(payload/name).read_bytes()
inputs=ROOT/'reports/v57_dmm_inputs.json';inputs.write_text(json.dumps({'test57_packed':sorted(index)}));outputs=ROOT/'reports/v57_dmm_critical_check.json';subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['test57_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v57_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 57 (targeted rear-shirt deformation test)

INSTALL - DEADLOCK MOD MANAGER
1. Fully close Deadlock.
2. Disable older Invoker builds and other Rem replacements.
3. Import this ZIP as a new local mod and enable it.
4. Restart Deadlock and select Rem.
If asked for a VPK, extract this ZIP and select young_invoker_rem_build57.vpk.
To uninstall, disable it and restart the game.

WHAT CHANGED
This targets the clothing beneath the cape. Build 45 changed only the
helper graph; Build 46 introduced clothing weight smoothing. Later belt
work in Build 50 anchored a wide part of the rear shirt to the waist.
Reverting only the cape left that later shirt deformation in place.

Build 57 adjusts 275 rear-shirt source vertices toward their pre-belt
anatomical weights. The change is strongest outside the belt support zone;
a small 2-percent release also reaches the deep waist, with a smooth rear
fade. Standing surface error after compilation is below 0.55 mm.
The accepted belt, sleeves, trousers and other clothes remain unchanged.

The cape mesh, entire physics block, original floor guard, skeleton and all
procedural controls are IDENTICAL to Build 56. No new cape rig, anchors,
collision boxes, belt helpers or additional constraints are introduced.
All other assets, including orbs, book, helper, projectiles and voices stay.

VALIDATION / LIMITS
Across 105 controlled animation poses the targeted change reduces measured
cape/torso intersections. It removes about 51 percent of the EXTRA contacts
associated with later waist anchoring, not 36 percent of all intersections.
All 24 belt/hanging-end contact results match Build 56, including its
existing baseline contacts; this does not claim zero belt intersections.
Full resource/dependency/packed-byte/CRC/ZIP and original DMM critical-file
checks pass. No critical global ability/hero/generic tables are included.

This is an IN-GAME TEST CANDIDATE. Check backward and diagonal running,
firing, turning and crouching. The analysis uses posed meshes without
native cloth simulation and establishes a contributor, not the entire
cause of the reported sticking. Existing cape overlaps can remain.
Preview images fade the cape material for inspection only; runtime
materials and lighting are unchanged.

NOTES / CREDITS
Shared Octarine replacement affects other heroes; subtitles retain Rem
text and some shared hit/whiz sounds stay stock. Historical intro-freeze
report remains unconfirmed.
Dota 2 / Deadlock assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build57.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build57.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build57.vpk','README.txt'] and z.read('young_invoker_rem_build57.vpk')==vpk.read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
report={'passed':True,'version':p['version'],'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'full_resource_parse_count':2290,'visual_review':visual,'unchanged_build56_resources':len(owned)-len(audit['changed_resources']),'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'modsite_zip':str(zipname),'modsite_zip_sha256':hashlib.sha256(zipname.read_bytes()).hexdigest(),'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v57_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
