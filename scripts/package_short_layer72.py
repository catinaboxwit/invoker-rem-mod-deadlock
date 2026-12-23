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


p = json.loads((ROOT / 'config/runtime_v72_plan.json').read_text())
audit = json.loads((ROOT / 'reports/v72_content_audit.json').read_text())
visual = json.loads((ROOT / 'reports/v72_visual_review.json').read_text())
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
parse = (ROOT / 'reports/v72_full_parse.log').read_text()
assert 'Processed 2295 resources:' in parse
assert not any(t in parse.lower() for t in ('exception', 'failed to', 'error:'))

stock = entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')) | entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
missing = sorted({r + '_c' for name in owned for r in refs((payload / name).read_bytes()) if r + '_c' not in owned and (r + '_c').lower() not in stock})
assert not missing, missing
vpk = ROOT / 'dist' / ('young_invoker_rem_' + p['version'] + '.vpk')
resources = pack(payload, vpk)
index = entries(vpk)
assert set(index) == owned
assert vpk.read_bytes() == (ROOT / 'reports/v72_review.vpk').read_bytes()
for name in owned:
    assert read_entry(vpk, index[name]) == (payload / name).read_bytes()

inputs, outputs = ROOT / 'reports/v72_dmm_inputs.json', ROOT / 'reports/v72_dmm_critical_check.json'
inputs.write_text(json.dumps({'build72_packed': sorted(index)}))
subprocess.run(['node', str(ROOT / 'scripts/check_dmm_critical_paths_v43.cjs'), str(inputs), str(outputs)], cwd=ROOT, check=True, capture_output=True, text=True)
detector = json.loads(outputs.read_text())
assert detector['build72_packed'] == {'usesCriticalPaths': False, 'criticalPaths': []}
verify = subprocess.check_output([str(ROOT / 'tools/cli/Source2Viewer-CLI.exe'), '-i', str(vpk), '--vpk_verify'], encoding='utf8')
assert 'Success.' in verify
(ROOT / 'reports/v72_vpk_verify.log').write_text(verify)

readme = 'YOUNG INVOKER FOR REM - BUILD72: DETACHED SUPPORTED SHORT LAYER\nBuild70 is reverted. Baseline is69; intermediate71 was not distributed.\nShort tendrils are separated into an authored mesh named DetachedShort72.\nThe accepted69 idle silhouette is baked into the new torso bind space.\nThe complete piece moves8cm outward initially, then about1.43cm farther\nto establish a2.5cm nearest-projected-vertex layering margin over the long\nstrands. Its torso-facing top curl is smoothed without collapsing the\noriginal thickness completely. Long geometry/physics return exactly69.\n\nThe short piece is supported as one rigid layer by spine3. Mixed torso/\ncloth weights are removed from its rendered vertices. It moves with the\nhero, but its own cloth flapping is disabled. This prevents animated skin\nweights from stretching/curving its top into the torso. Long tendrils keep\ncloth motion and heavy mass. The short piece is a separate SOURCE mesh;\nthe compiler may batch same-material surfaces into a combined draw.\n\nSix refitted depth guards follow the same torso frame as the short mesh.\nThe upper roof, layer masks, body and flat floor guards remain. These are\nfinite collision approximations, not true triangle self-collision or a\nguarantee that moving long strands can never cross an edge. Check rear\nlayer order and shoulder overlap in Deadlock. The viewer cannot simulate\nlong cloth or guards. The floor is root-relative, not terrain tracing.\nUnused original inner proxy outputs remain for compatibility; their\nmotion no longer skins the supported short mesh.\n\nAll69 masses/integrators are retained. The first357 skeleton entries remain\nindex-identical; some unused short cloth bones reorder after364. Existing\nnamed parents/binds remain within compile precision.189 finite poses:\nprotected long/collar/bow/tie/other surfaces match69 exactly. Short edge\nlengths remain rigid to about1.2e-6 relative error across tested poses.\nOnly hero model changes;2294 compiled resources are byte identical to69.\nAll2295 parse; dependencies, VPK bytes/CRC, ZIP and DMM checks pass.\nNine opaque previews inspected. Native collision/order untested.\n\nClose Deadlock; disable older Invoker/Rem entries; import and enable this\nfresh ZIP, then restart. Use young_invoker_rem_build72.vpk if asked.\nDisable/restart to uninstall. No installation or publication was performed.\nDota2/Deadlock assets: Valve. Book strap adapted from Rem & Relaxation.\n'.replace('\n','\r\n').encode('utf8')
site = ROOT / 'dist/mod-site'
site.mkdir(exist_ok=True)
zipname = site / 'Young_Invoker_for_Rem_0.1.0_Build72.zip'
with zipfile.ZipFile(zipname, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(vpk, 'young_invoker_rem_build72.vpk')
    z.writestr('README.txt', readme)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None
    assert z.namelist() == ['young_invoker_rem_build72.vpk', 'README.txt']
    assert z.read('young_invoker_rem_build72.vpk') == vpk.read_bytes()
runtime_zip = vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(vpk, vpk.name)
with zipfile.ZipFile(runtime_zip) as z:
    assert z.testzip() is None and z.namelist() == [vpk.name]
    assert z.read(vpk.name) == vpk.read_bytes()

report = {
    'passed': True, 'version': p['version'], 'base_build': 69,
    'compiled_resources': len(owned), 'resources': resources,
    'content_audit': audit, 'full_resource_parse_count': len(owned),
    'visual_review': visual, 'unchanged_build69_resources': len(old_owned) - len(audit['changed_resources']),
    'missing_dependencies': missing, 'dmm_critical_check': detector,
    'vpk_crc_and_zip_integrity_verified': True, 'vpk_sha256': sha(vpk),
    'modsite_zip': str(zipname), 'modsite_zip_sha256': sha(zipname),
    'runtime_zip': str(runtime_zip), 'runtime_zip_sha256': sha(runtime_zip),
    'live_game_tested': False, 'installed': False, 'published': False,
}
(ROOT / 'reports/v72_package_audit.json').write_text(json.dumps(report, indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report, indent=2))
print('PACKAGED', zipname)
print('VPK SHA256', report['vpk_sha256'])
