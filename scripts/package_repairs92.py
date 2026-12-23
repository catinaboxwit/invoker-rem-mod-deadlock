"""Package Build92 separately, checking resource references and archive bytes."""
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
p=json.loads((ROOT/'config/runtime_v92_plan.json').read_text());audit=json.loads((ROOT/'reports/v92_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v92_visual_review.json').read_text());cloth=json.loads((ROOT/'reports/build92/authoring.json').read_text())
for key in ('passed','entire_physics_block_byte_exact91','all_bone_binds_preserved91','all_facial_morphs_preserved','all_lining_pairs_exact_same_positions_and_skin','all_lining_winding_opposite','gold_base_uniform','gold_baked_highlights_removed','gold_no_emission_or_authored_rim','no_added_simulation_work'):assert audit[key],key
assert audit['source_proper_piercings_before']==112 and audit['source_proper_piercings_after']==0 and audit['skeletal_pose_samples']==147
assert audit['paired_surface_max_pose_error_m']<1e-7
assert audit['min_buckle_rear_contact_mm']>0 and audit['max_buckle_rear_contact_mm']<2.5
assert visual['passed'] and visual['payload_hashes']==audit['payload_hashes']
for sample in visual['samples']:assert Path(sample['path']).is_file()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
base,payload=ROOT/p['base'],ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};old_owned={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert old_owned<=owned
changed={n for n in old_owned if (payload/n).read_bytes()!=(base/n).read_bytes()};added=owned-old_owned;assert changed==set(audit['changed_resources']) and added==set(audit['added_resources']);assert len(changed)==2
assert all(sha(payload/n)==h for n,h in audit['payload_hashes'].items())
parse=(ROOT/'reports/v92_full_parse.log').read_text();assert f'Processed {len(owned)} resources:' in parse;assert not any(s in parse.lower() for s in ('exception','failed to','error:'))
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'));missing=sorted({r+'_c' for n in owned for r in refs((payload/n).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v92_review.vpk').read_bytes()
for n in owned:assert read_entry(vpk,index[n])==(payload/n).read_bytes()
inputs,outputs=ROOT/'reports/v92_dmm_inputs.json',ROOT/'reports/v92_dmm_critical_check.json';inputs.write_text(json.dumps({'build92_packed':sorted(index)}));subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],cwd=ROOT,check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['build92_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
editor=json.loads((ROOT/'reports/cape_editor_test92.json').read_text());assert editor['passed']
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v92_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM - BUILD 92: CAPE LINING AND FLUSH GOLD BUCKLE
Long cape lining now shares the outer surface's tessellation, positions and
skin weights, with opposite winding and original purple lining UVs.
Eliminates the112 pre-existing internal piercings; matching front/back skin
prevents independent lining motion. Keeps current cape layout and physics.
Shallow6mm round buckle follows the waistband, seated about1mm from its front
surface instead of floating2-3cm away. Original engraved normal detail remains.
Uniform gold base with full metalness, ~0.35 roughness, no emission or authored
rim highlight; removes the painted orange highlights from the old color map.
Shirt, enlarged front bow, short strands, belt band/ends and facial morphs
preserved. ENTIRE PHYS block byte-identical91: no new simulation/guards.
147 skeletal poses,23 previews, package/reference/CRC checks and editor pass.
Previews do not execute Deadlock's cloth solver; native idle/movement and
lighting still need an in-game check. No automatic installation/publication.
Disable older builds, fully close Deadlock, import ZIP, then relaunch.
Use young_invoker_rem_build92.vpk if asked. Disable/restart to uninstall.
Valve assets; book strap adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build92.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build92.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build92.vpk','README.txt'] and z.read('young_invoker_rem_build92.vpk')==vpk.read_bytes()
runtime_zip=vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip,'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(runtime_zip) as z:assert z.testzip() is None and z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
report={'passed':True,'version':p['version'],'base_build':91,'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'visual_review':visual,'unchanged_build91_resources':len(old_owned)-len(changed),'added_resources':sorted(added),'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':sha(vpk),'modsite_zip':str(zipname),'modsite_zip_sha256':sha(zipname),'runtime_zip':str(runtime_zip),'runtime_zip_sha256':sha(runtime_zip),'older_builds_preserved':True,'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v92_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
