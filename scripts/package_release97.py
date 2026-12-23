"""Package Build97 separately, checking resource references and archive bytes."""
import hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def refs(blob):
    _,header,_,offset,count=struct.unpack_from('<IHHII',blob);assert header==12;out=[]
    for i in range(count):
        at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',blob,at)
        if tag!=b'RERL':continue
        raw=blob[at+4+rel:at+4+rel+size];off,n=struct.unpack_from('<II',raw)
        for j in range(n):
            pos=off+j*16;_,relative=struct.unpack_from('<QI',raw,pos);start=pos+8+relative;out.append(raw[start:raw.index(0,start)].decode())
    return out
p=json.loads((ROOT/'config/runtime_v97_plan.json').read_text());audit=json.loads((ROOT/'reports/v97_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v97_visual_review.json').read_text());cloth=json.loads((ROOT/'reports/build97/authoring.json').read_text())
for key in ('passed','all_geometry_and_skin_byte_exact96','physics_byte_exact96','book_material_parameters_except_normal_path_exact96','safe_private_texture_cleanup','belt_exact_requested_color_and_borders','book_closed_carry_preserved'):assert audit[key],key
assert visual['passed'] and visual['payload_hashes']==audit['payload_hashes']
for sample in visual['samples']:assert Path(sample['path']).is_file()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
base,payload=ROOT/p['base'],ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};old_owned={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert old_owned-owned==set(audit['removed_resources'])
changed={n for n in old_owned&owned if (payload/n).read_bytes()!=(base/n).read_bytes()};added=owned-old_owned;assert changed==set(audit['changed_resources']) and added==set(audit['added_resources']);assert p['hero_model']+'_c' in changed and len(changed)==4
assert all(sha(payload/n)==h for n,h in audit['payload_hashes'].items())
parse=(ROOT/'reports/v97_full_parse.log').read_text();assert f'Processed {len(owned)} resources:' in parse;assert not any(s in parse.lower() for s in ('exception','failed to','error:'))
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'));missing=sorted({r+'_c' for n in owned for r in refs((payload/n).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v97_review.vpk').read_bytes()
for n in owned:assert read_entry(vpk,index[n])==(payload/n).read_bytes()
inputs,outputs=ROOT/'reports/v97_dmm_inputs.json',ROOT/'reports/v97_dmm_critical_check.json';inputs.write_text(json.dumps({'build97_packed':sorted(index)}));subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],cwd=ROOT,check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['build97_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v97_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM - BUILD 97: RELEASE CLEANUP AND BELT/BOOK POLISH
Deep brown belt #260602 with lighter top/bottom piping. Reading-only book
clearance adjustment; capelet geometry and physics remain intact.
Retains96 champagne buckle, shorter neck, belt tuck,95 camera-orb correction.
Two book-strap normal maps reduced2048 to1024 with vector renormalization;
8MiB less mip payload when loaded. Unreferenced/superseded textures removed.
Physics/rig/animations and all mesh/skin data remain96. GPU/frame time has
not been benchmarked. Native reading/cape/FX need an in-game smoke test.
This is a cosmetic Rem replacement with Persona voice, book/dragon and
elemental effects. Subtitles/hero name remain Rem. Shared soul-container
model and generic soul particles also change visuals when playing others.
Close Deadlock, disable older Invoker builds and conflicting Rem/soul mods,
import this ZIP, then relaunch. Use young_invoker_rem_build97.vpk if asked.
Uninstall by disabling this entry and restarting. Contains compiled assets
only; no config, global hero/ability tables, scripts or executables.
No installation/publication performed. Valve assets; book strap adapted
from Rem & Relaxation. See the local release audit for measured asset counts
and the remaining CPU/LOD/FX and in-game validation limitations.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build97.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build97.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build97.vpk','README.txt'] and z.read('young_invoker_rem_build97.vpk')==vpk.read_bytes()
runtime_zip=vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip,'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(runtime_zip) as z:assert z.testzip() is None and z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
report={'passed':True,'version':p['version'],'base_build':96,'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'visual_review':visual,'unchanged_build96_resources':len(old_owned)-len(changed),'added_resources':sorted(added),'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':sha(vpk),'modsite_zip':str(zipname),'modsite_zip_sha256':sha(zipname),'runtime_zip':str(runtime_zip),'runtime_zip_sha256':sha(runtime_zip),'older_builds_preserved':True,'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v97_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
