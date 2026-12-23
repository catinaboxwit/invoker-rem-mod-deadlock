"""Package the isolated 35-degree cape pivot on Build 60."""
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


p = json.loads((ROOT / 'config/runtime_v61_plan.json').read_text())
audit = json.loads((ROOT / 'reports/v61_content_audit.json').read_text())
visual = json.loads((ROOT / 'reports/v61_visual_review.json').read_text())
assert audit['passed'] and visual['passed']
base, payload = ROOT / p['base'], ROOT / p['payload']
owned = {f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()}
old_owned = {f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}
assert old_owned <= owned
assert owned - old_owned == set(audit['added_resources'])
assert {n for n in old_owned if (payload / n).read_bytes() != (base / n).read_bytes()} == set(audit['changed_resources'])
assert len(owned) == 2295 and len(audit['added_resources']) == 0 and len(audit['changed_resources']) == 1
assert all(sha(payload / n) == h for n, h in audit['payload_hashes'].items())
assert visual['payload_hashes'] == audit['payload_hashes']
for sample in visual['samples']:
    assert Path(sample['path']).is_file()
parse = (ROOT / 'reports/v61_full_parse.log').read_text()
assert 'Processed 2295 resources:' in parse
assert not any(t in parse.lower() for t in ('exception', 'failed to', 'error:'))

stock = entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')) | entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
missing = sorted({r + '_c' for name in owned for r in refs((payload / name).read_bytes()) if r + '_c' not in owned and (r + '_c').lower() not in stock})
assert not missing, missing
vpk = ROOT / 'dist' / ('young_invoker_rem_' + p['version'] + '.vpk')
resources = pack(payload, vpk)
index = entries(vpk)
assert set(index) == owned
assert vpk.read_bytes() == (ROOT / 'reports/v61_review.vpk').read_bytes()
for name in owned:
    assert read_entry(vpk, index[name]) == (payload / name).read_bytes()

inputs, outputs = ROOT / 'reports/v61_dmm_inputs.json', ROOT / 'reports/v61_dmm_critical_check.json'
inputs.write_text(json.dumps({'build61_packed': sorted(index)}))
subprocess.run(['node', str(ROOT / 'scripts/check_dmm_critical_paths_v43.cjs'), str(inputs), str(outputs)], cwd=ROOT, check=True, capture_output=True, text=True)
detector = json.loads(outputs.read_text())
assert detector['build61_packed'] == {'usesCriticalPaths': False, 'criticalPaths': []}
verify = subprocess.check_output([str(ROOT / 'tools/cli/Source2Viewer-CLI.exe'), '-i', str(vpk), '--vpk_verify'], encoding='utf8')
assert 'Success.' in verify
(ROOT / 'reports/v61_vpk_verify.log').write_text(verify)

readme = 'YOUNG INVOKER FOR REM\nVersion: 0.1.0 - Build 61 (35-degree long cape top pivot)\n\nINSTALL - DEADLOCK MOD MANAGER\n1. Fully close Deadlock.\n2. Disable older Invoker builds and other Rem replacements.\n3. Import this ZIP as a new local mod and enable it.\n4. Restart Deadlock and select Rem.\nIf asked for a VPK, extract this ZIP and select young_invoker_rem_build61.vpk.\nTo uninstall, disable it and restart the game.\n\nWHAT CHANGED\nBased on Build 60. Only the two longest cape strands are pitched backward\n35 degrees around their top edge, clockwise in a side view facing right.\n432 vertices / 552 triangles rotate rigidly: original widths, lengths,\nUVs, topology, texture pixels and skin weights are preserved.\nThe matching 20 proxy cage points (including four anchors) rotate with\nthem. Native bone offsets are regenerated from the moved cloth cage.\nThe skeleton, bone binds, short center cape, collar, bow, tie, guards,\ncloth motion settings, and all other model features remain unchanged.\nOnly the hero compiled model differs from Build 60: 2294 resources are\nbyte identical. No new bones, materials or textures are added.\n\nVALIDATION / LIMITS\nAcross 105 exported skeletal poses, long-panel / rear-torso crossing\ntriangle observations fall from 6749 (Build 60) to 103 (Build 61), about\n98.5 percent. This measures the rotated long strands only, without native\ncloth simulation. It does not establish that other cape pieces are clear\nor that live collision and motion are fixed. Raw crouch/melee poses still\nshow strong flaring and some layer intersections. Maximum tested raw\nlong-panel edge ratio is 2.32x (Build 60: 1.99x); do not interpret the\ncrossing reduction as improvement in every deformation metric.\n\n189 pose samples are finite; protected model surfaces (including the short\ncape/collar/bow/tie) match Build 60 exactly. All 2295 resources parse.\nDependencies, packed bytes, VPK CRC, both ZIPs and DMM 2.3.0 critical-file\nchecks pass. Nine compiled opaque previews inspected. No live game test.\n\nTest idle settling, turning, forward/backward running, crouch, casting,\nmelee and floor contact. An existing performance preset may affect cloth.\nIn the standalone Model Preview, click Refresh latest to load Build 61.\nThat viewer does not simulate native cloth or collision.\n\nNOTES / CREDITS\nShared Octarine replacement affects other heroes; subtitles retain Rem\ntext and some shared hit/whiz sounds stay stock. Historical intro-freeze\nreport remains unconfirmed.\nDota 2 / Deadlock assets: Valve.\nBook strap geometry adapted from Rem & Relaxation.\n'.replace('\n', '\r\n').encode('utf8')
site = ROOT / 'dist/mod-site'
site.mkdir(exist_ok=True)
zipname = site / 'Young_Invoker_for_Rem_0.1.0_Build61.zip'
with zipfile.ZipFile(zipname, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(vpk, 'young_invoker_rem_build61.vpk')
    z.writestr('README.txt', readme)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None
    assert z.namelist() == ['young_invoker_rem_build61.vpk', 'README.txt']
    assert z.read('young_invoker_rem_build61.vpk') == vpk.read_bytes()
runtime_zip = vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(vpk, vpk.name)
with zipfile.ZipFile(runtime_zip) as z:
    assert z.testzip() is None and z.namelist() == [vpk.name]
    assert z.read(vpk.name) == vpk.read_bytes()

report = {
    'passed': True, 'version': p['version'], 'base_build': 60,
    'compiled_resources': len(owned), 'resources': resources,
    'content_audit': audit, 'full_resource_parse_count': len(owned),
    'visual_review': visual, 'unchanged_build60_resources': len(old_owned) - len(audit['changed_resources']),
    'missing_dependencies': missing, 'dmm_critical_check': detector,
    'vpk_crc_and_zip_integrity_verified': True, 'vpk_sha256': sha(vpk),
    'modsite_zip': str(zipname), 'modsite_zip_sha256': sha(zipname),
    'runtime_zip': str(runtime_zip), 'runtime_zip_sha256': sha(runtime_zip),
    'live_game_tested': False, 'installed': False, 'published': False,
}
(ROOT / 'reports/v61_package_audit.json').write_text(json.dumps(report, indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report, indent=2))
print('PACKAGED', zipname)
print('VPK SHA256', report['vpk_sha256'])
