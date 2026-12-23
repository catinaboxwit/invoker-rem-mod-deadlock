"""Pack the audited clothing-weight candidate, retaining Build.45's helper fix."""
import hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry

p=json.loads((ROOT/'config/runtime_v55_plan.json').read_text());audit=json.loads((ROOT/'reports/v55_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v55_visual_review.json').read_text());assert audit['passed'] and visual['passed'];base=ROOT/p['base'];payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}==set(audit['changed_resources'])
parse=(ROOT/'reports/v55_full_parse.log').read_text();assert 'Processed 2290 resources:' in parse and not any(t in parse.lower() for t in ('exception','failed to','error:'))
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
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v55_review.vpk').read_bytes()
for name in owned:assert read_entry(vpk,index[name])==(payload/name).read_bytes()
inputs=ROOT/'reports/v55_dmm_inputs.json';inputs.write_text(json.dumps({'test55_packed':sorted(index)}));outputs=ROOT/'reports/v55_dmm_critical_check.json';subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['test55_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v55_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 55 (shared cape layers / stable ribbons test)

INSTALL - DEADLOCK MOD MANAGER
1. Close Deadlock completely.
2. Disable older Invoker builds and other Rem replacement mods.
3. Import this ZIP as a new local mod and enable it.
4. Restart Deadlock and select Rem.
If requested, extract this ZIP and select young_invoker_rem_build55.vpk.
To uninstall, disable it and restart the game.

BUILD 55
The earlier ribbon collision setup did not fix the reported clipping and
introduced jitter in game. This version removes its opposing guards and
independent ribbon spring motion.
The hanging yellow ribbons follow the nearby cape surface using blended
skin weights, with fitted outside clearance. They move with the cloth;
they no longer flap independently. The stitched roots remain supported.
Both faces of the long cape now share the same cloth deformation at each
of 140 paired locations. This prevents the outer fabric and lining from
moving independently through each other, a possible source of the moving
purple patches. Original cape shape, UVs, materials and colors remain.
Large free folds are limited: maximum free cape travel is 3 Source units
(76 mm), with stronger attraction and less compressible bend links.
Genuine purple lining remains visible when the inside faces the camera.

Build 54's right-palm orb position and matching shot origin are retained,
as are the book, overhead reading/camera gaze, sleeves, belt, animations,
voices, helper and other effects. Only the hero resource changes.

TEST CANDIDATE
Check the yellow ribbon and outer cape from behind while standing, running,
turning and crouching. Compare the purple patches under changing lighting.
The structural shell/lining pairing, 45 compiled pose samples, all resource
parses/dependencies/CRC/ZIP and original DMM critical-file checks pass.
Preview images use compiled geometry and an offline cloth approximation.
Residual offline contacts remain, particularly in crouch; crouch crossing
counts are worse than the previous build in this approximation.
Native game physics and lighting remain unverified. This is a targeted
fix candidate, not a guarantee of no remaining cloth intersections.

No critical global ability, hero or generic-data tables are included.
Shared Octarine replacement affects other heroes; subtitles retain Rem
text and some shared hit/whiz sounds remain stock. The historical intro
freeze report remains unconfirmed.

CREDITS
Dota 2 / Deadlock assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build55.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build55.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build55.vpk','README.txt'] and z.read('young_invoker_rem_build55.vpk')==vpk.read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
report={'passed':True,'version':p['version'],'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'full_resource_parse_count':2290,'visual_review':visual,'unchanged_build54_resources':len(owned)-len(audit['changed_resources']),'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'modsite_zip':str(zipname),'modsite_zip_sha256':hashlib.sha256(zipname.read_bytes()).hexdigest(),'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v55_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
