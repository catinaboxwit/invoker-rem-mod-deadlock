"""Package Build91 separately, checking resource references and archive bytes."""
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
p=json.loads((ROOT/'config/runtime_v91_plan.json').read_text());audit=json.loads((ROOT/'reports/v91_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v91_visual_review.json').read_text());cloth=json.loads((ROOT/'reports/build91/cloth_authoring.json').read_text())
for key in ('passed','all_integrators_masses_collision_masks_and_guards_exact90','physics_exact_except_listed_front_bow_spatial_fields','all_facial_morphs_preserved','original_alpha_channel_byte_exact','body_rgb_source_unchanged','compiled_body_alpha_test_enabled','front_button_and_rear_cape_preserved','gold_reflective_without_emission','original_tail_width_and_height_restored','old_archives_hash_verified'):assert audit[key],key
assert audit['new_guards_or_simulated_controls']==0 and audit['skeletal_pose_samples']==147
contact=json.loads((ROOT/'reports/build91/belt_contact_audit.json').read_text());assert contact['passed'] and contact['poses']==147
assert visual['passed'] and visual['payload_hashes']==audit['payload_hashes']
for sample in visual['samples']:assert Path(sample['path']).is_file()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
base,payload=ROOT/p['base'],ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};old_owned={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert old_owned<=owned
changed={n for n in old_owned if (payload/n).read_bytes()!=(base/n).read_bytes()};added=owned-old_owned;assert changed==set(audit['changed_resources']) and added==set(audit['added_resources']);assert len(changed)==2
assert all(sha(payload/n)==h for n,h in audit['payload_hashes'].items())
parse=(ROOT/'reports/v91_full_parse.log').read_text();assert f'Processed {len(owned)} resources:' in parse;assert not any(s in parse.lower() for s in ('exception','failed to','error:'))
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'));missing=sorted({r+'_c' for n in owned for r in refs((payload/n).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v91_review.vpk').read_bytes()
for n in owned:assert read_entry(vpk,index[n])==(payload/n).read_bytes()
inputs,outputs=ROOT/'reports/v91_dmm_inputs.json',ROOT/'reports/v91_dmm_critical_check.json';inputs.write_text(json.dumps({'build91_packed':sorted(index)}));subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],cwd=ROOT,check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['build91_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
editor=json.loads((ROOT/'reports/cape_editor_test91.json').read_text());assert editor['passed']
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v91_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM - BUILD 91: BELT, BOW AND SHIRT HEM
Original-proportion belt ends and circular sculpted gold buckle, with a
closed 4mm beveled leather waistband and 3mm hanging-end shells.
Uses existing bones and offline garment fitting; no new simulated controls
or collision guards. Reflective gold uses metal/roughness masks, no glow.
Entire FRONT bow (knot, loops and tails) enlarged 1.4x beneath fixed button;
matching front-tie proxy/rest geometry scales with it.
Original shirt opacity cutout restored without changing the authored RGB;
64 original hem cards follow their local shirt attachment rather than waist.
Rear cape geometry and motion settings retain Build90. All integrators,
masses, guards and masks are exact90; only front-bow spatial physics fields
change. Skeletal previews do not execute Deadlock's native cloth solver.
147 sampled poses, resource/dependency/archive checks and 18 renders checked;
in-game motion and lighting still require testing. No automatic install.
Disable older versions, fully close Deadlock, import this ZIP and relaunch.
Use young_invoker_rem_build91.vpk if asked. Disable/restart to uninstall.
Valve assets; book strap adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build91.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build91.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build91.vpk','README.txt'] and z.read('young_invoker_rem_build91.vpk')==vpk.read_bytes()
runtime_zip=vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip,'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(runtime_zip) as z:assert z.testzip() is None and z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
report={'passed':True,'version':p['version'],'base_build':90,'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'belt_contact_audit':contact,'visual_review':visual,'unchanged_build90_resources':len(old_owned)-len(changed),'added_resources':sorted(added),'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':sha(vpk),'modsite_zip':str(zipname),'modsite_zip_sha256':sha(zipname),'runtime_zip':str(runtime_zip),'runtime_zip_sha256':sha(runtime_zip),'older_builds_preserved':True,'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v91_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
