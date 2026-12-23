"""Package normal cape lengths on Build 72."""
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


p = json.loads((ROOT / 'config/runtime_v82_plan.json').read_text())
audit = json.loads((ROOT / 'reports/v82_content_audit.json').read_text())
visual = json.loads((ROOT / 'reports/v82_visual_review.json').read_text())
assert audit['passed'] and visual['passed']
assert audit['shirt_source_and_morphs_exact78']
assert audit['flat_short_mesh_and_cage']
assert audit['all_physics_except_short_collision_bit_and_ancestor_masks_exact80']
assert audit['all_long_nodes_guards_floor_masses_integrators_and_output_masks_exact80']
assert audit['short_body_floor_capelet_mask_membership_preserved80']
assert audit['layer_order_dense_grid']['short_to_long']['reversed_samples']==0
base, payload = ROOT / p['base'], ROOT / p['payload']
owned = {f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()}
old_owned = {f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}
assert old_owned <= owned
assert owned - old_owned == set(audit['added_resources'])
assert {n for n in old_owned if (payload / n).read_bytes() != (base / n).read_bytes()} == set(audit['changed_resources'])
assert len(owned) == 2295 and len(audit['added_resources']) == 0 and set(audit['changed_resources']) == {p['hero_model']+'_c'}
assert all(sha(payload / n) == h for n, h in audit['payload_hashes'].items())
assert visual['payload_hashes'] == audit['payload_hashes']
for sample in visual['samples']:
    assert Path(sample['path']).is_file()
parse = (ROOT / 'reports/v82_full_parse.log').read_text()
assert 'Processed 2295 resources:' in parse
assert not any(t in parse.lower() for t in ('exception', 'failed to', 'error:'))

stock = entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')) | entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
missing = sorted({r + '_c' for name in owned for r in refs((payload / name).read_bytes()) if r + '_c' not in owned and (r + '_c').lower() not in stock})
assert not missing, missing
vpk = ROOT / 'dist' / ('young_invoker_rem_' + p['version'] + '.vpk')
resources = pack(payload, vpk)
index = entries(vpk)
assert set(index) == owned
assert vpk.read_bytes() == (ROOT / 'reports/v82_review.vpk').read_bytes()
for name in owned:
    assert read_entry(vpk, index[name]) == (payload / name).read_bytes()

inputs, outputs = ROOT / 'reports/v82_dmm_inputs.json', ROOT / 'reports/v82_dmm_critical_check.json'
inputs.write_text(json.dumps({'build82_packed': sorted(index)}))
subprocess.run(['node', str(ROOT / 'scripts/check_dmm_critical_paths_v43.cjs'), str(inputs), str(outputs)], cwd=ROOT, check=True, capture_output=True, text=True)
detector = json.loads(outputs.read_text())
assert detector['build82_packed'] == {'usesCriticalPaths': False, 'criticalPaths': []}
verify = subprocess.check_output([str(ROOT / 'tools/cli/Source2Viewer-CLI.exe'), '-i', str(vpk), '--vpk_verify'], encoding='utf8')
assert 'Success.' in verify
(ROOT / 'reports/v82_vpk_verify.log').write_text(verify)

readme = 'YOUNG INVOKER FOR REM - BUILD82: BUILD80 RECOVERY / SHORT SEPARATOR TEST\nBuild81 caused an in-game regression and its changes are discarded.\nRestores Build80 body guards, floor, long-strand collision masks, output\nbone masks, masses, damping and visible layout exactly.\nOnly removes collision bit16 from the12 simulated short-strand points,\nplus recomputing their broad-phase ancestor masks. Short body, floor,\ncapelet and ribbon guard participation remains as in80.\nAll visible meshes, flat short strands, UVs and materials exact80.\nThis is an isolated correction, not a verified native physics fix.\nThe original twitching or purple flashes may still require in-game work.\nDisable Build81 and older builds, close Deadlock, import ZIP and restart.\nUse young_invoker_rem_build82.vpk if asked. Disable/restart to uninstall.\nNo automatic installation/publication. Valve assets; book strap adapted\nfrom Rem & Relaxation.\n'.replace('\n','\r\n').encode('utf8')
site = ROOT / 'dist/mod-site'
site.mkdir(exist_ok=True)
zipname = site / 'Young_Invoker_for_Rem_0.1.0_Build82.zip'
with zipfile.ZipFile(zipname, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(vpk, 'young_invoker_rem_build82.vpk')
    z.writestr('README.txt', readme)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None
    assert z.namelist() == ['young_invoker_rem_build82.vpk', 'README.txt']
    assert z.read('young_invoker_rem_build82.vpk') == vpk.read_bytes()
runtime_zip = vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(vpk, vpk.name)
with zipfile.ZipFile(runtime_zip) as z:
    assert z.testzip() is None and z.namelist() == [vpk.name]
    assert z.read(vpk.name) == vpk.read_bytes()

report = {
    'passed': True, 'version': p['version'], 'base_build': 80,
    'compiled_resources': len(owned), 'resources': resources,
    'content_audit': audit, 'full_resource_parse_count': len(owned),
    'visual_review': visual, 'unchanged_build80_resources': len(old_owned) - len(audit['changed_resources']),
    'missing_dependencies': missing, 'dmm_critical_check': detector,
    'vpk_crc_and_zip_integrity_verified': True, 'vpk_sha256': sha(vpk),
    'modsite_zip': str(zipname), 'modsite_zip_sha256': sha(zipname),
    'runtime_zip': str(runtime_zip), 'runtime_zip_sha256': sha(runtime_zip),
    'live_game_tested': False, 'installed': False, 'published': False,
}
(ROOT / 'reports/v82_package_audit.json').write_text(json.dumps(report, indent=2))
vpk.with_suffix('.manifest.json').write_text(json.dumps(report, indent=2))
print('PACKAGED', zipname)
print('VPK SHA256', report['vpk_sha256'])
