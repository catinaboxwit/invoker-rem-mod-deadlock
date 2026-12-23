"""Verify the completed packages and document the accepted Build 99 variants."""
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path
from runtime_common import ROOT


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


out = ROOT / 'reports/build99'
summary_path = out / 'variants.json'
summary = json.loads(summary_path.read_text())
assert {r['variant'] for r in summary['variants']} == {
    'no_custom_soul_container', 'octarine_all_heroes'
}
reports = []
critical_input = {}
for item in summary['variants']:
    name = item['variant']
    report = json.loads((ROOT / f'reports/v99_{name}_package_audit.json').read_text())
    assert report['passed'] and not report['missing_dependencies_against_current_game']
    assert report['retained_resources_byte_identical98']
    assert report['hero_model_and_physics_byte_identical98']
    assert digest(report['vpk']) == report['vpk_sha256']
    assert digest(report['modsite_zip']) == report['modsite_zip_sha256']
    with zipfile.ZipFile(report['modsite_zip']) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == [Path(report['vpk']).name, 'README.txt']
        assert hashlib.sha256(archive.read(Path(report['vpk']).name)).hexdigest() == report['vpk_sha256']
    log = (out / f'{name}_parse.log').read_text()
    assert f"Processed {report['resources']} resources:" in log
    assert not re.search(r'exception|\bfailed\b|\berror\b', log, re.I), log
    assert 'Success.' in (out / f'{name}_vpk_verify.log').read_text()
    critical_input[name] = [r['path'] for r in report['resource_manifest']]
    reports.append(report)

critical_paths = out / 'dmm_critical_paths_input.json'
critical_paths.write_text(json.dumps(critical_input, indent=2))
subprocess.run([
    'node', str(ROOT / 'scripts/check_dmm_critical_paths_v43.cjs'),
    str(critical_paths), str(out / 'dmm_critical_paths.json')
], cwd=ROOT, check=True)
critical = json.loads((out / 'dmm_critical_paths.json').read_text())
assert all(not critical[r['variant']]['usesCriticalPaths'] for r in reports)

stock, global_core = reports
assert stock['variant'] == 'no_custom_soul_container'
old = json.loads((ROOT / 'reports/v98_package_audit.json').read_text())
assert digest(old['modsite_zip']) == old['modsite_zip_sha256']
assert global_core['vpk_sha256'] == old['vpk_sha256']
assert len(stock['removed_resources']) == 16
assert stock['shared_soul_overrides_absent'] and not global_core['shared_soul_overrides_absent']

summary['default_variant'] = 'no_custom_soul_container'
summary['full_resource_parse_verified'] = True
summary['dmm_critical_paths_checked_against_version'] = '2.3.0'
summary_path.write_text(json.dumps(summary, indent=2))

plan = json.loads((ROOT / 'config/runtime_v98_plan.json').read_text())
shared = sorted({'models/props_gameplay/soul_container/soul_container.vmdl_c',
                 *[p + '_c' for p in plan['core_color_particles']]})
plan.update({
    'version': '0.1.0-runtime-test.99-stock-souls-default',
    'build_kind': 'packaging-only variants; compiled character and source content inherited from Build 98',
    'base': 'staging/v98_compiled',
    'payload': 'staging/v99_no_custom_soul_container_compiled',
    'authoring_source_plan': 'config/runtime_v98_plan.json',
    'compile_sources': [],
    'default_variant': 'no_custom_soul_container',
    'vessel_status': 'No shared soul model or holding-gold overrides; uses game or separately installed soul assets',
    'container_model': '',
    'container_material': '',
    'purple_core_material': '',
    'core_color_particles': [],
    'excluded_shared_soul_paths': shared,
    'rem_only_soul_scope_implemented': False,
    'variant_bundles': [{
        'variant': r['variant'], 'label': r['label'],
        'payload': str(Path(r['payload']).relative_to(ROOT)).replace('\\', '/'),
        'custom_soul_scope': r['custom_soul_scope'],
        'modsite_zip': r['modsite_zip'],
    } for r in reports],
})
(ROOT / 'config/runtime_v99_plan.json').write_text(json.dumps(plan, indent=2))

instructions = '''YOUNG INVOKER FOR REM - BUILD 99 DOWNLOAD VARIANTS

Upload these two ZIPs as separate downloadable files on the SAME mod page.
Use the file descriptions below so players can choose through Manage Files.
These are complete alternatives: select only ONE, then Apply.

DEFAULT / RECOMMENDED
Display label: Invoker - no custom soul container
File: Young_Invoker_for_Rem_0.1.0_Build99_No_Custom_Soul_Container.zip
Complete Rem character mod with the normal game soul visuals. Does not
override the shared soul container or holding-gold effects. A separate soul
mod can still override those assets.

OPTIONAL
Display label: Invoker - Octarine (all heroes)
File: Young_Invoker_for_Rem_0.1.0_Build99_Octarine_All_Heroes.zip
Complete Rem character mod plus the legacy Octarine container and purple
soul effects on ALL HEROES. This is deliberately global, not Rem-only.

Disable older Invoker builds before switching, including Build 98. Do not
enable both Build 99 alternatives together. Close Deadlock before applying
the change, then relaunch fully. Merely importing the stock ZIP alongside
an enabled older global version does not remove that older override.

When updating the mod page, feature the stock-soul download as the default.
Keep older archives for rollback, but make their global soul scope clear if
they remain available. Uploading a new file does not uninstall old copies.
Local imports do not add files to the remote submission.

Both retain Build 98's character, book placement, clothing and physics.
No verified Rem-only selector was found for these shared game assets in
the asset-only setup; the user selected this default/optional fallback.
No files have been uploaded, installed, enabled or published by this task.

Manager instructions:
https://docs.deadlockmods.app/using-mod-manager/library
'''
(ROOT / 'dist/mod-site/Build99_Variant_Instructions.txt').write_text(instructions, encoding='ascii')

checkpoint = f'''BUILD 99 CHECKPOINT - 2026-11-22

Stock souls are now the default. Optional download: Octarine (all heroes).
User explicitly accepted this fallback after no verified Rem-only selector
was found for the shared model/effects in this asset-only setup.

Default ZIP: {Path(stock['modsite_zip']).name}
Default label: Invoker - no custom soul container
Removes 9 shared soul overrides and 7 unused private Octarine resources.
Does not package vanilla replacements: the game or a separate soul mod
supplies those paths. Keeps all Rem-specific page/feather/elemental effects.
{stock['resources']} resources; all retained bytes exactly Build 98.
ZIP SHA256 {stock['modsite_zip_sha256']}
VPK SHA256 {stock['vpk_sha256']}

Optional ZIP: {Path(global_core['modsite_zip']).name}
Optional label: Invoker - Octarine (all heroes)
{global_core['resources']} resources; VPK byte-for-byte identical to Build 98.
ZIP SHA256 {global_core['modsite_zip_sha256']}
VPK SHA256 {global_core['vpk_sha256']}

Both full resource parses, direct references against current installed
Deadlock citadel/core archives, VPK CRC/readback, ZIP integrity, and the
cached DMM 2.3.0 critical-path predicate pass. Character and PHYS unchanged;
no new bones, colliders, solver work or runtime scripts. No in-game test
performed. Build 98's existing cloth, opening-transition and performance
validation limitations carry over; this is not a new game-version port.
Build 98 archive preserved. No game/profile/install/upload/publication writes.

Upload the two ZIPs as separate files on the same mod page. Select ONE full
variant in Manage Files, Apply, and fully restart Deadlock. Disable Build 98
and other older global variants when switching to stock souls. Instructions:
dist/mod-site/Build99_Variant_Instructions.txt
Current default plan: config/runtime_v99_plan.json. Source content/game
fields inherit Build 98 read-only; repackage with build_soul_variants99.py
--include-global, parse both payloads, then finalize_soul_variants99.py.
Audits: reports/v99_*_package_audit.json; reports/build99/variants.json.

'''
(out / 'CHANGES.md').write_text(checkpoint, encoding='ascii')
for name in ('README.md', 'RESUME.md'):
    path = ROOT / name
    previous = path.read_bytes()
    if not previous.startswith(b'BUILD 99 CHECKPOINT'):
        path.write_bytes(checkpoint.encode('ascii') + previous)
print('BUILD 99 READY: stock souls default; optional Octarine applies to all heroes.')
