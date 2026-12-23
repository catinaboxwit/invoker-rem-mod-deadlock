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


p = json.loads((ROOT / 'config/runtime_v64_plan.json').read_text())
audit = json.loads((ROOT / 'reports/v64_content_audit.json').read_text())
visual = json.loads((ROOT / 'reports/v64_visual_review.json').read_text())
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
parse = (ROOT / 'reports/v64_full_parse.log').read_text()
assert 'Processed 2295 resources:' in parse
assert not any(t in parse.lower() for t in ('exception', 'failed to', 'error:'))

stock = entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')) | entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
missing = sorted({r + '_c' for name in owned for r in refs((payload / name).read_bytes()) if r + '_c' not in owned and (r + '_c').lower() not in stock})
assert not missing, missing
vpk = ROOT / 'dist' / ('young_invoker_rem_' + p['version'] + '.vpk')
resources = pack(payload, vpk)
index = entries(vpk)
assert set(index) == owned
assert vpk.read_bytes() == (ROOT / 'reports/v64_review.vpk').read_bytes()
for name in owned:
    assert read_entry(vpk, index[name]) == (payload / name).read_bytes()

inputs, outputs = ROOT / 'reports/v64_dmm_inputs.json', ROOT / 'reports/v64_dmm_critical_check.json'
inputs.write_text(json.dumps({'build64_packed': sorted(index)}))
subprocess.run(['node', str(ROOT / 'scripts/check_dmm_critical_paths_v43.cjs'), str(inputs), str(outputs)], cwd=ROOT, check=True, capture_output=True, text=True)
detector = json.loads(outputs.read_text())
assert detector['build64_packed'] == {'usesCriticalPaths': False, 'criticalPaths': []}
verify = subprocess.check_output([str(ROOT / 'tools/cli/Source2Viewer-CLI.exe'), '-i', str(vpk), '--vpk_verify'], encoding='utf8')
assert 'Success.' in verify
(ROOT / 'reports/v64_vpk_verify.log').write_text(verify)

readme = 'YOUNG INVOKER FOR REM - BUILD 64: CAPE LAYERS\nBased on63. Short inner strands sit on top of long strands from the rear.\nInner cape lower portions rotate15deg backward with up to11cm rear offset.\nThe offset/rotation blend out at the top; upper35mm stays at the previous\njoin and attaches to spine3, releasing smoothly into the original skin.\nThis keeps both short strands emerging together below the shoulder drape.\nTheir matching16 proxy points receive the same fit. Long strand geometry,\n35deg angle,1.6x mass and freer motion settings remain. Inner support stays.\n\nSix oriented box patches follow the inner cloth bones. A separate upper\nroof guard follows spine3. Native collision masks use bit16 for long\nstrands and bit32 for short strands. Inner patches affect only long\nstrands; roof affects both. Body/floor masks include these layers.\nThese are fitted collision approximations, not triangle self-collision.\nThey cannot guarantee zero crossing at edges, fast turns or every pose.\nNo native game test performed. Raw crouch/melee retain folding/flaring.\nRaw inner-edge stretch reaches3.51x on small edges in sampled FK poses;\nthose previews do not simulate the cloth solver or collision guards.\n\nClose Deadlock, disable older Invoker/Rem replacements, import and enable\nthis fresh ZIP, then restart. If asked use young_invoker_rem_build64.vpk.\nTo uninstall disable and restart. No automatic installation/publication.\n\nTest rear layer order in idle, turning, running, crouch, cast, melee and\njumps. Verify the top stays below the shoulder drape and long strands stay\nbeneath the short ones. Ground support remains a root-relative flat guard,\nnot terrain tracing. Viewer Refresh latest selects64 but cannot simulate\ncloth, layer collision, settling or floor response.\n\nAll2295 resources parse; dependencies, VPK bytes/CRC, ZIP and DMM checks\npass. All non-inner surfaces preserve63 poses. Skeleton order/binds stay.\nOnly hero model changes;2294 resources are byte identical to63.\nDota2/Deadlock assets: Valve. Book strap adapted from Rem & Relaxation.\n'.replace('\n','\r\n').encode('utf8')
site = ROOT / 'dist/mod-site'
site.mkdir(exist_ok=True)
zipname = site / 'Young_Invoker_for_Rem_0.1.0_Build64.zip'
with zipfile.ZipFile(zipname, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(vpk, 'young_invoker_rem_build64.vpk')
    z.writestr('README.txt', readme)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None
    assert z.namelist() == ['young_invoker_rem_build64.vpk', 'README.txt']
    assert z.read('young_invoker_rem_build64.vpk') == vpk.read_bytes()
runtime_zip = vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(vpk, vpk.name)
with zipfile.ZipFile(runtime_zip) as z:
    assert z.testzip() is None and z.namelist() == [vpk.name]
    assert z.read(vpk.name) == vpk.read_bytes()

report = {
    'passed': True, 'version': p['version'], 'base_build': 63,
    'compiled_resources': len(owned), 'resources': resources,
    'content_audit': audit, 'full_resource_parse_count': len(owned),
    'visual_review': visual, 'unchanged_build63_resources': len(old_owned) - len(audit['changed_resources']),
    'missing_dependencies': missing, 'dmm_critical_check': detector,
    'vpk_crc_and_zip_integrity_verified': True, 'vpk_sha256': sha(vpk),
    'modsite_zip': str(zipname), 'modsite_zip_sha256': sha(zipname),
    'runtime_zip': str(runtime_zip), 'runtime_zip_sha256': sha(runtime_zip),
    'live_game_tested': False, 'installed': False, 'published': False,
}
(ROOT / 'reports/v64_package_audit.json').write_text(json.dumps(report, indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report, indent=2))
print('PACKAGED', zipname)
print('VPK SHA256', report['vpk_sha256'])
