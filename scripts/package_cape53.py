"""Pack the audited clothing-weight candidate, retaining Build.45's helper fix."""
import hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry

p=json.loads((ROOT/'config/runtime_v53_plan.json').read_text());audit=json.loads((ROOT/'reports/v53_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v53_visual_review.json').read_text());assert audit['passed'] and visual['passed'];base=ROOT/p['base'];payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}==set(audit['changed_resources'])
parse=(ROOT/'reports/v53_full_parse.log').read_text();assert 'Processed 2290 resources:' in parse and not any(t in parse.lower() for t in ('exception','failed to','error:'))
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
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v53_review.vpk').read_bytes()
for name in owned:assert read_entry(vpk,index[name])==(payload/name).read_bytes()
inputs=ROOT/'reports/v53_dmm_inputs.json';inputs.write_text(json.dumps({'test53_packed':sorted(index)}));outputs=ROOT/'reports/v53_dmm_critical_check.json';subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['test53_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v53_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 53 (ribbon collision / cape shading test)

INSTALL - DEADLOCK MOD MANAGER
1. Fully close Deadlock.
2. Disable older Invoker versions and other Rem replacements.
3. Import this ZIP as a new local mod and enable it.
4. Launch Deadlock with mods enabled and select Rem.
If asked for a VPK, extract this ZIP and choose young_invoker_rem_build53.vpk.
To remove, disable the mod and fully restart Deadlock.
Rem & Relaxation is not required.

BUILD 53
- Adds cape-following collision guards used exclusively by the yellow rear
  ribbon chain, so ribbon motion is kept above the cape surface. Keeps the
  original ribbon roots; adds up to 12 mm of clearance along the hanging ends.
- Increases ribbon damping and limits excessive folding toward the cape.
  Sleeve mass, damping, movement limits and collisions are preserved.
- Rebuilds split cape and shoulder normals after previous mesh fitting.
  Repairs 19 triangles whose old normals opposed the fitted surface.
- Keeps cape point positions physically simulated, but removes independent
  point-frame rolling that could rotate lining and normal maps through the
  outer face. This can change the cape's shading during deep bends.
- Preserves Build 52's smaller book, opening, straps and camera-facing orbs,
  as well as the accepted belt, animations, voices and effects.

TEST CANDIDATE
Check the yellow ribbons from behind while standing, running, turning and
crouching. They should remain on top without sticking out or shaking.
Check cape surfaces for moving purple patches under several light sources.
The original purple lining remains visible when looking at the inside.
Preview images use compiled geometry and an offline cloth approximation;
Valve's native physics and game lighting have not been executed here.
This is a targeted improvement, not a guarantee of zero cloth intersections.
45 compiled pose checks, full resource parsing, dependency, CRC/ZIP and
original DMM critical-path checks pass. Only hero and its updated morph
texture change; the other 2,288 resources are identical to Build 52.

NOTES / CREDITS
Shared Octarine soul-container replacement affects other heroes.
Subtitles retain Rem dialogue; some shared hit/whiz sounds remain stock.
No critical global ability, hero or generic-data tables are included.
The old third-party intro-freeze report remains unconfirmed.
Dota 2 / Deadlock assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build53.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build53.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build53.vpk','README.txt'] and z.read('young_invoker_rem_build53.vpk')==vpk.read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
report={'passed':True,'version':p['version'],'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'full_resource_parse_count':2290,'visual_review':visual,'unchanged_build52_resources':len(owned)-2,'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'modsite_zip':str(zipname),'modsite_zip_sha256':hashlib.sha256(zipname.read_bytes()).hexdigest(),'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v53_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
