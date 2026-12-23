"""Wrap the unchanged Test.44 VPK and a short public installation README."""
import hashlib,json,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'dist/young_invoker_rem_0.1.0-runtime-test.44-upright-reading-book.vpk'
manifest=json.loads(source.with_suffix('.manifest.json').read_text())
blob=source.read_bytes();digest=hashlib.sha256(blob).hexdigest()
assert manifest['passed'] and digest==manifest['vpk_sha256']
assert manifest['dmm_2_3_0_production_critical_predicate']['test44_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}

readme="""YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 44 (test build)

Replaces Rem with Dota 2's Young Invoker persona, including the book,
elemental orbs, forged-spirit helper, voice lines and themed effects.

INSTALL - DEADLOCK MOD MANAGER 2.3.0 (STORMIX & TEAM)
1. Close Deadlock completely.
2. Disable older versions of this mod and other Rem replacement mods,
   including Rem & Relaxation.
3. Import this ZIP as a new local mod in Deadlock Mod Manager.
   Keep the ZIP intact; you do not need to extract it first.
4. Enable Young Invoker for Rem, then launch Deadlock through your
   usual Mod Manager setup. Select Rem to use the replacement.

If your manager asks for a VPK instead, extract the ZIP and select
young_invoker_rem_build44.vpk. The README is not installed into the game.

UPDATE / REMOVE
Disable the previous version before enabling this one. To remove the
mod, disable it in Mod Manager and fully restart Deadlock.

NOTES
- Everything needed is included; Rem & Relaxation is not required.
- The Octarine soul-container replacement also appears on other heroes.
- Dialogue subtitles retain Rem's original text. Some shared hit/whiz
  sounds still use the game's originals.
- This package contains no critical global ability/hero/data overrides;
  it passes Mod Manager 2.3.0's critical-file check.
- Build 44 corrects the reading book's orientation. Preview and package
  checks pass; this latest correction still needs in-game confirmation.

CREDITS
Dota 2 and Deadlock character, audio and effect assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
"""
directory=ROOT/'dist/mod-site';directory.mkdir(parents=True,exist_ok=True)
readme_bytes=readme.replace('\n','\r\n').encode('utf8')
(directory/'README.txt').write_bytes(readme_bytes)
output=directory/'Young_Invoker_for_Rem_0.1.0_Build44.zip'
vpk_name='young_invoker_rem_build44.vpk'
with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    z.writestr(vpk_name,blob)
    z.writestr('README.txt',readme_bytes)
with zipfile.ZipFile(output) as z:
    assert z.namelist()==[vpk_name,'README.txt']
    assert z.testzip() is None
    assert z.read(vpk_name)==blob and z.read('README.txt')==readme_bytes
report={'passed':True,'source_build':manifest['version'],'zip':str(output.relative_to(ROOT)),'contents':[vpk_name,'README.txt'],'vpk_byte_identical_to_test44':True,'vpk_sha256':digest,'zip_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'zip_bytes':output.stat().st_size,'zip_crc_and_content_checks_passed':True,'critical_file_check_retained':True,'uploaded':False}
(ROOT/'reports/v44_modsite_package.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
