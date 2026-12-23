"""Pack the audited clothing-weight candidate, retaining Build.45's helper fix."""
import hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry

p=json.loads((ROOT/'config/runtime_v48_plan.json').read_text());audit=json.loads((ROOT/'reports/v48_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v48_visual_review.json').read_text());assert audit['passed'] and visual['passed'];base=ROOT/p['base'];payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}=={p['hero_model']+'_c'}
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
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v48_review.vpk').read_bytes()
for name in owned:assert read_entry(vpk,index[name])==(payload/name).read_bytes()
inputs=ROOT/'reports/v48_dmm_inputs.json';inputs.write_text(json.dumps({'test48_packed':sorted(index)}));outputs=ROOT/'reports/v48_dmm_critical_check.json';subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['test48_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v48_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 48 (sleeves / full waist wrap / cape test)

INSTALL - DEADLOCK MOD MANAGER
1. Fully close Deadlock.
2. Disable older Invoker versions and other Rem replacement mods.
3. Add this ZIP as a new local mod and enable this Rem replacement.
4. Launch Deadlock with mods enabled and select Rem.

If a VPK is requested, extract this ZIP and choose
young_invoker_rem_build48.vpk. Rem & Relaxation is not required.
To remove the mod, disable it and fully restart Deadlock.

BUILD 48
- Halves both sleeves' permitted movement away from their animated
  drape targets and adds velocity damping. The accepted hanging
  direction, sleeve mass, gravity and hand posture are retained.
  This targets roughly half the walking flap; visible motion needs
  in-game comparison and is not guaranteed to scale exactly by half.
- Refits BOTH the brown belt and wide blue waist band/panels over the
  shirt, with the upper portions following the shirt's skin weights.
- Rebuilds the long outer cape panels with directly simulated render
  controls, cross bracing and an additional cape-only torso guard.
- Retains the existing book opening, orbs, neck limits, animations,
  clothing paint and Build 45 helper graph correction.

TESTING
Walk, turn, strafe and stop repeatedly to compare sleeve flap with 47.
Watch both waist bands from front/back in idle, crouching and running.
Check the long outer cape panels while turning, jumping and landing.
Also check the raised-book idle and return to carrying the closed book.
Compiled parameter, geometry, pose and package checks pass. Native
cloth simulation and remaining clipping require in-game testing.
Build 47 is the rollback; do not enable both versions together.

NOTES / CREDITS
The shared Octarine soul-container replacement affects other heroes.
Subtitles retain Rem's dialogue; some shared hit/whiz sounds stay stock.
No critical global ability, hero or generic-data tables are included.
The previously reported intro hang remains unconfirmed.
Dota 2 / Deadlock assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build48.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build48.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build48.vpk','README.txt'] and z.read('young_invoker_rem_build48.vpk')==vpk.read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
report={'passed':True,'version':p['version'],'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'visual_review':visual,'unchanged_build47_resources':len(owned)-1,'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'modsite_zip':str(zipname),'modsite_zip_sha256':hashlib.sha256(zipname.read_bytes()).hexdigest(),'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v48_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
