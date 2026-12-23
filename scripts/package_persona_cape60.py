"""Package the audited original-persona cape reconstruction on Build 59."""
import hashlib
import json
import struct
import subprocess
import zipfile
from pathlib import Path

from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries, read_entry


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def refs(blob):
    _, header, _, offset, count = struct.unpack_from('<IHHII', blob)
    assert header == 12
    out = []
    for i in range(count):
        at = 8 + offset + 12 * i
        tag, rel, size = struct.unpack_from('<4sII', blob, at)
        if tag != b'RERL':
            continue
        raw = blob[at + 4 + rel:at + 4 + rel + size]
        off, n = struct.unpack_from('<II', raw)
        for j in range(n):
            pos = off + j * 16
            _, relative = struct.unpack_from('<QI', raw, pos)
            begin = pos + 8 + relative
            out.append(raw[begin:raw.index(0, begin)].decode())
    return out


p = json.loads((ROOT / 'config/runtime_v60_plan.json').read_text())
audit = json.loads((ROOT / 'reports/v60_content_audit.json').read_text())
visual = json.loads((ROOT / 'reports/v60_visual_review.json').read_text())
assert audit['passed'] and visual['passed']
base, payload = ROOT / p['base'], ROOT / p['payload']
owned = {f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()}
old_owned = {f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}
assert old_owned <= owned
assert owned - old_owned == set(audit['added_resources'])
assert {n for n in old_owned if (payload / n).read_bytes() != (base / n).read_bytes()} == set(audit['changed_resources'])
assert len(owned) == 2295 and len(audit['added_resources']) == 5 and len(audit['changed_resources']) == 2
assert all(sha(payload / n) == h for n, h in audit['payload_hashes'].items())
assert visual['payload_hashes'] == audit['payload_hashes']
for sample in visual['samples']:
    assert Path(sample['path']).is_file()
parse = (ROOT / 'reports/v60_full_parse.log').read_text()
assert 'Processed 2295 resources:' in parse
assert not any(t in parse.lower() for t in ('exception', 'failed to', 'error:'))

stock = entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')) | entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
missing = sorted({r + '_c' for name in owned for r in refs((payload / name).read_bytes()) if r + '_c' not in owned and (r + '_c').lower() not in stock})
assert not missing, missing
vpk = ROOT / 'dist' / ('young_invoker_rem_' + p['version'] + '.vpk')
resources = pack(payload, vpk)
index = entries(vpk)
assert set(index) == owned
assert vpk.read_bytes() == (ROOT / 'reports/v60_review.vpk').read_bytes()
for name in owned:
    assert read_entry(vpk, index[name]) == (payload / name).read_bytes()

inputs, outputs = ROOT / 'reports/v60_dmm_inputs.json', ROOT / 'reports/v60_dmm_critical_check.json'
inputs.write_text(json.dumps({'build60_packed': sorted(index)}))
subprocess.run(['node', str(ROOT / 'scripts/check_dmm_critical_paths_v43.cjs'), str(inputs), str(outputs)], cwd=ROOT, check=True, capture_output=True, text=True)
detector = json.loads(outputs.read_text())
assert detector['build60_packed'] == {'usesCriticalPaths': False, 'criticalPaths': []}
verify = subprocess.check_output([str(ROOT / 'tools/cli/Source2Viewer-CLI.exe'), '-i', str(vpk), '--vpk_verify'], encoding='utf8')
assert 'Success.' in verify
(ROOT / 'reports/v60_vpk_verify.log').write_text(verify)

readme = '''YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 60 (original persona cape reconstruction)

INSTALL - DEADLOCK MOD MANAGER
1. Fully close Deadlock.
2. Disable older Invoker builds and other Rem replacements.
3. Import this ZIP as a new local mod and enable it.
4. Restart Deadlock and select Rem.
If asked for a VPK, extract this ZIP and select young_invoker_rem_build60.vpk.
To uninstall, disable it and restart the game.

WHAT CHANGED
Built on Build 59. The previous long cape, collar, rear bow/ribbons and
front tie meshes and their active cloth configuration are replaced with
fresh original Dota Invoker Persona assets fitted to this Rem model.
The cape uses a fresh material/texture namespace. The old shared atlas
remains only where retained accessories and belt still require it.

Recovered the original four cloth cages: 89 proxy points, 17 fixed and
72 moving, driving 23 garment bones. Ten original tail bones are added;
the existing collar/bow/tie bones are refitted. Original regional damping,
attraction, gravity direction, rod structure, 110 soft offsets and two
fit matrices are retained, with acceleration scaled for this model.
Three cape-only torso capsules are fitted to the body. Moving cage points
start at least 8 mm outside these guards; fixed attachments stay fixed.
Other clothing, belt, book, orbs, helper, animations, FX and VO retain
Build 59 behavior. No shared default materials or game tables overridden.

VALIDATION / LIMITS
All 2295 resources parse; dependencies, VPK bytes and CRC, ZIP contents,
and DMM 2.3.0 critical-path checks pass. Nine protected model primitives
match Build 59 exactly across 189 exported animation pose samples.
Compiled opaque previews cover idle, running, crouch, casting, melee
and reading. These previews do not run Deadlock's native cloth solver.
Some raw skeletal poses still fold or intersect, especially crouch/melee.
Neither zero clipping nor stable live cloth motion has been verified.

Please test idle, turning, forward/backward movement, crouching, casting,
melee and floor contact in game. This is a runtime test candidate.
An existing global performance preset may affect cloth simulation.
In the standalone Model Preview, click Refresh latest to load Build 60.
Its viewer does not simulate native cloth or collision.

NOTES / CREDITS
Shared Octarine replacement affects other heroes; subtitles retain Rem
text and some shared hit/whiz sounds stay stock. Historical intro-freeze
report remains unconfirmed.
Dota 2 / Deadlock assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
'''.replace('\n', '\r\n').encode('utf8')
site = ROOT / 'dist/mod-site'
site.mkdir(exist_ok=True)
zipname = site / 'Young_Invoker_for_Rem_0.1.0_Build60.zip'
with zipfile.ZipFile(zipname, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(vpk, 'young_invoker_rem_build60.vpk')
    z.writestr('README.txt', readme)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None
    assert z.namelist() == ['young_invoker_rem_build60.vpk', 'README.txt']
    assert z.read('young_invoker_rem_build60.vpk') == vpk.read_bytes()
runtime_zip = vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(vpk, vpk.name)
with zipfile.ZipFile(runtime_zip) as z:
    assert z.testzip() is None and z.namelist() == [vpk.name]
    assert z.read(vpk.name) == vpk.read_bytes()

report = {
    'passed': True, 'version': p['version'], 'base_build': 59,
    'compiled_resources': len(owned), 'resources': resources,
    'content_audit': audit, 'full_resource_parse_count': len(owned),
    'visual_review': visual, 'unchanged_build59_resources': len(old_owned) - len(audit['changed_resources']),
    'missing_dependencies': missing, 'dmm_critical_check': detector,
    'vpk_crc_and_zip_integrity_verified': True, 'vpk_sha256': sha(vpk),
    'modsite_zip': str(zipname), 'modsite_zip_sha256': sha(zipname),
    'runtime_zip': str(runtime_zip), 'runtime_zip_sha256': sha(runtime_zip),
    'live_game_tested': False, 'installed': False, 'published': False,
}
(ROOT / 'reports/v60_package_audit.json').write_text(json.dumps(report, indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report, indent=2))
print('PACKAGED', zipname)
print('VPK SHA256', report['vpk_sha256'])
