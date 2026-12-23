"""Pack the audited clothing-weight candidate, retaining Build.45's helper fix."""
import hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry

p=json.loads((ROOT/'config/runtime_v52_plan.json').read_text());audit=json.loads((ROOT/'reports/v52_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v52_visual_review.json').read_text());assert audit['passed'] and visual['passed'];base=ROOT/p['base'];payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}=={n+'_c' for n in p['compile_sources']}
parse=(ROOT/'reports/v52_full_parse.log').read_text();assert 'Processed 2290 resources:' in parse and not any(t in parse.lower() for t in ('exception','failed to','error:'))
orb_visual=json.loads((ROOT/'reports/v52_orb_visual.json').read_text());assert orb_visual['passed'];loose=json.loads((ROOT/'reports/v52_loose_audit.json').read_text());assert loose['passed']
assert all(__import__('hashlib').sha256((payload/n).read_bytes()).hexdigest()==h for n,h in audit['payload_hashes'].items())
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
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v52_review.vpk').read_bytes()
for name in owned:assert read_entry(vpk,index[name])==(payload/name).read_bytes()
inputs=ROOT/'reports/v52_dmm_inputs.json';inputs.write_text(json.dumps({'test52_packed':sorted(index)}));outputs=ROOT/'reports/v52_dmm_critical_check.json';subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['test52_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v52_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 52 (smaller book / camera-facing orbs test)

INSTALL - DEADLOCK MOD MANAGER
1. Fully close Deadlock.
2. Disable older Invoker versions and other Rem replacement mods.
3. Add this ZIP as a new local mod and enable it.
4. Launch Deadlock with mods enabled and select Rem.

If a VPK is requested, extract this ZIP and choose
young_invoker_rem_build52.vpk. Rem & Relaxation is not required.
To remove the mod, disable it and fully restart Deadlock.

BUILD 52
- Makes the carried book 20 percent smaller in closed, opening and open
  states. Cover rotations, opening delay and fitted wrap straps remain.
  The native carrying grip stays aligned with the hand.
- Also reduces the independent dropped/thrown book model by 20 percent.
  Existing gameplay hitboxes and ability definitions are preserved.
- Enlarged reading orbs look toward the CAMERA ITSELF. Their orientation
  catches up smoothly using native quaternion interpolation (0.10 per
  particle step; roughly 0.35 seconds to 90 percent at 60 updates/sec).
- Corrects the orb faces' sideways axis by 90 degrees. The camera-facing
  frame blends in during growth and returns to the old hand frame during
  shrinking. Orb size, orbital paths, effects and idle clips are retained.
- All Build 51 cloth/physics bytes, skeletal binds, character animations,
  voices, projectiles, belt and other non-book metadata are retained.

TESTING
This is an IN-GAME TEST CANDIDATE. Check book/hand contact and floor
clearance while idle, running, crouching and swinging. Check the reading
idle opens and closes, including the strap fit.
Wait for the orbs to enlarge, then slowly rotate the camera and make a
faster turn. Their faces should turn toward the camera after a brief lag.
Check the transition back to small hand orbs. The camera-dependent native
particle behavior still needs in-game confirmation; preview images are
reconstructions, not game captures.

The compiled book skin is checked in 45 poses. All resources parse and
package dependency, byte/CRC/ZIP and original DMM critical checks pass.
Build 51's remaining cape-clipping limitations are inherited unchanged.
The earlier intro-hang report remains unconfirmed.

NOTES / CREDITS
The shared Octarine soul-container replacement affects other heroes.
Subtitles retain Rem's dialogue; some shared hit/whiz sounds stay stock.
No critical global ability, hero or generic-data tables are included.
Dota 2 / Deadlock assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build52.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build52.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build52.vpk','README.txt'] and z.read('young_invoker_rem_build52.vpk')==vpk.read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
report={'passed':True,'version':p['version'],'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'orb_visual_review':orb_visual,'loose_book_audit':loose,'full_resource_parse_count':2290,'visual_review':visual,'unchanged_build51_resources':len(owned)-5,'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'modsite_zip':str(zipname),'modsite_zip_sha256':hashlib.sha256(zipname.read_bytes()).hexdigest(),'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v52_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
