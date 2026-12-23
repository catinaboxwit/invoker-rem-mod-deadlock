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


p = json.loads((ROOT / 'config/runtime_v62_plan.json').read_text())
audit = json.loads((ROOT / 'reports/v62_content_audit.json').read_text())
visual = json.loads((ROOT / 'reports/v62_visual_review.json').read_text())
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
parse = (ROOT / 'reports/v62_full_parse.log').read_text()
assert 'Processed 2295 resources:' in parse
assert not any(t in parse.lower() for t in ('exception', 'failed to', 'error:'))

stock = entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')) | entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
missing = sorted({r + '_c' for name in owned for r in refs((payload / name).read_bytes()) if r + '_c' not in owned and (r + '_c').lower() not in stock})
assert not missing, missing
vpk = ROOT / 'dist' / ('young_invoker_rem_' + p['version'] + '.vpk')
resources = pack(payload, vpk)
index = entries(vpk)
assert set(index) == owned
assert vpk.read_bytes() == (ROOT / 'reports/v62_review.vpk').read_bytes()
for name in owned:
    assert read_entry(vpk, index[name]) == (payload / name).read_bytes()

inputs, outputs = ROOT / 'reports/v62_dmm_inputs.json', ROOT / 'reports/v62_dmm_critical_check.json'
inputs.write_text(json.dumps({'build62_packed': sorted(index)}))
subprocess.run(['node', str(ROOT / 'scripts/check_dmm_critical_paths_v43.cjs'), str(inputs), str(outputs)], cwd=ROOT, check=True, capture_output=True, text=True)
detector = json.loads(outputs.read_text())
assert detector['build62_packed'] == {'usesCriticalPaths': False, 'criticalPaths': []}
verify = subprocess.check_output([str(ROOT / 'tools/cli/Source2Viewer-CLI.exe'), '-i', str(vpk), '--vpk_verify'], encoding='utf8')
assert 'Success.' in verify
(ROOT / 'reports/v62_vpk_verify.log').write_text(verify)

readme = 'YOUNG INVOKER FOR REM - BUILD 62: HANGING CAPE PHYSICS\nBased on Build 61. No geometry, texture, skeleton or attachment-angle edits.\n\nClose Deadlock, disable older Invoker/Rem replacements, import this fresh\nZIP and enable it. Restart the game. Extract young_invoker_rem_build62.vpk\nif the manager requests a VPK. Disable and restart to uninstall.\n\nThe 28 moving points on the long strands and shorter center cape now have\nmuch weaker animation attraction, tapered from goal paint .25 near the\nattachments to .08 at free ends. The compiled attraction is cubed: about\n.015625 to .000512. This lets gravity pull the panels away from their\nraised skeletal pose. Downward gravity remains 475.2 source units/s^2.\nDamping is 3 to 4.8 to retain movement while controlling oscillation.\nThe collar, rear bow, tie, sleeves and hair keep their prior settings.\n\nGround flags and 1 cm point collision radii are enabled on those 28 points.\nThe existing broad, flat guard below root_motion now includes cape layer8.\nThis is a ROOT-RELATIVE FLOOR GUARD, not terrain tracing: it follows the\ncharacter in jumps and cannot match slopes, steps or ledges. Installed\nCitadel tool documentation says Dota heightmap ground collision is not\nimplemented in Citadel. Ground flags alone do not establish terrain support.\nTorso guards and all other floor-guard dimensions are unchanged.\n\nAll compiled resources parse, dependencies resolve, and VPK/ZIP/DMM checks\npass. Native fields and 189 unchanged raw animation poses are checked.\nOnly the hero model resource changes; 2294 resources remain byte identical.\nNO NATIVE GAME TEST: droop, settling, stability and contact need in-game\nverification. Test idle settling, turning, running, crouching, casting,\nmelee, jumping and floor contact. A performance preset may disable cloth.\n\nThe standalone viewer does NOT simulate cloth. Build62 will look like61\nthere, including raised panels. Refresh latest selects62 but cannot show\nthis physics change. Blender pose exports have the same limitation.\n\nValve owns the Dota 2/Deadlock assets. Book strap adapted from Rem & Relaxation.\nInherited shared Octarine replacement affects other heroes; subtitles\nretain Rem text and some shared hit/whiz sounds stay stock.\n'.replace('\n','\r\n').encode('utf8')
site = ROOT / 'dist/mod-site'
site.mkdir(exist_ok=True)
zipname = site / 'Young_Invoker_for_Rem_0.1.0_Build62.zip'
with zipfile.ZipFile(zipname, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(vpk, 'young_invoker_rem_build62.vpk')
    z.writestr('README.txt', readme)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None
    assert z.namelist() == ['young_invoker_rem_build62.vpk', 'README.txt']
    assert z.read('young_invoker_rem_build62.vpk') == vpk.read_bytes()
runtime_zip = vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(vpk, vpk.name)
with zipfile.ZipFile(runtime_zip) as z:
    assert z.testzip() is None and z.namelist() == [vpk.name]
    assert z.read(vpk.name) == vpk.read_bytes()

report = {
    'passed': True, 'version': p['version'], 'base_build': 61,
    'compiled_resources': len(owned), 'resources': resources,
    'content_audit': audit, 'full_resource_parse_count': len(owned),
    'visual_review': visual, 'unchanged_build61_resources': len(old_owned) - len(audit['changed_resources']),
    'missing_dependencies': missing, 'dmm_critical_check': detector,
    'vpk_crc_and_zip_integrity_verified': True, 'vpk_sha256': sha(vpk),
    'modsite_zip': str(zipname), 'modsite_zip_sha256': sha(zipname),
    'runtime_zip': str(runtime_zip), 'runtime_zip_sha256': sha(runtime_zip),
    'live_game_tested': False, 'installed': False, 'published': False,
}
(ROOT / 'reports/v62_package_audit.json').write_text(json.dumps(report, indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report, indent=2))
print('PACKAGED', zipname)
print('VPK SHA256', report['vpk_sha256'])
