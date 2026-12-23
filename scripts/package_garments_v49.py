"""Pack the audited clothing-weight candidate, retaining Build.45's helper fix."""
import hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry

p=json.loads((ROOT/'config/runtime_v49_plan.json').read_text());audit=json.loads((ROOT/'reports/v49_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v49_visual_review.json').read_text());assert audit['passed'] and visual['passed'];base=ROOT/p['base'];payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}=={p['hero_model']+'_c'}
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
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v49_review.vpk').read_bytes()
for name in owned:assert read_entry(vpk,index[name])==(payload/name).read_bytes()
inputs=ROOT/'reports/v49_dmm_inputs.json';inputs.write_text(json.dumps({'test49_packed':sorted(index)}));outputs=ROOT/'reports/v49_dmm_critical_check.json';subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['test49_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v49_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 49 (waist wrap / cape surface cloth test)

INSTALL - DEADLOCK MOD MANAGER
1. Fully close Deadlock.
2. Disable older Invoker versions and other Rem replacement mods.
3. Add this ZIP as a new local mod and enable this Rem replacement.
4. Launch Deadlock with mods enabled and select Rem.

If a VPK is requested, extract this ZIP and choose
young_invoker_rem_build49.vpk. Rem & Relaxation is not required.
To remove the mod, disable it and fully restart Deadlock.

BUILD 49
- Refits the brown belt AND the full blue waist section. The old weight
  filter missed most of the wide blue section. Local shirt folds are
  tucked, and the wrap uses actual shirt triangle samples for its fit.
- Replaces the long outer cape's sparse bone skinning with 280 native
  surface controls: 48 fixed shoulder anchors and 232 simulated points.
  Fabric edge lengths and bend links limit stretching and folding.
- Adds a neutral cape frame to reduce inherited Rem torso-pose distortion.
- Uses torso/hip/thigh guards on an isolated collision layer for the new
  cape surface. Existing sleeves, inner cape and other cloth keep their
  masses, gravity and damping. The Build 48 sleeve reduction is retained.
- Retains original character animations, book opening, orbs, neck, voices,
  projectile effects and the helper graph correction.

TESTING
This is an IN-GAME TEST CANDIDATE, not a confirmed clipping-free release.
Check both waist sections from front/back in idle, crouching and running.
Watch the long cape while walking, turning, jumping, landing and casting.
Check its shoulder attachments, bending, body clearance and performance.
Check the book-reading idle and return to closed carry.

Compiled mesh/skin/physics parameters and protected animation checks
pass. Sampled waist intersections are eliminated; the offline cape test
reduces contact but still flags contact in casts/crouches. Cloth previews use an offline approximation; Valve's native solver
may behave differently. Do not publish this candidate as a verified fix
without an in-game comparison. Build 48 is the rollback.

NOTES / CREDITS
The shared Octarine soul-container replacement affects other heroes.
Subtitles retain Rem's dialogue; some shared hit/whiz sounds stay stock.
No critical global ability, hero or generic-data tables are included.
The previously reported intro hang remains unconfirmed.
Dota 2 / Deadlock assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build49.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build49.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build49.vpk','README.txt'] and z.read('young_invoker_rem_build49.vpk')==vpk.read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
report={'passed':True,'version':p['version'],'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'visual_review':visual,'unchanged_build48_resources':len(owned)-1,'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'modsite_zip':str(zipname),'modsite_zip_sha256':hashlib.sha256(zipname.read_bytes()).hexdigest(),'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v49_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
