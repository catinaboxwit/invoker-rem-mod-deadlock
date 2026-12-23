"""Package Build93 separately, checking resource references and archive bytes."""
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
p=json.loads((ROOT/'config/runtime_v93_plan.json').read_text());audit=json.loads((ROOT/'reports/v93_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v93_visual_review.json').read_text());cloth=json.loads((ROOT/'reports/build93/authoring.json').read_text())
for key in ('passed','entire_physics_block_byte_exact92','all_bone_binds_preserved92','all_facial_morphs_preserved','source_edits_limited_to_shirt_layers_and_belt','white_follows_blue_instead_of_independent_leg_panels','band_has_uniform_skin_and_smooth_profile','band_closed_manifold','folded_belt_closed_manifold','leather_wrinkle_normal_removed'):assert audit[key],key
assert audit['new_solver_controls_or_guards']==0 and audit['skeletal_pose_samples']==147
assert audit['white_lining_pair_max_pose_error_m']<1e-7 and audit['band_thickness_m']==.006
assert cloth['white_reference_vertex_clearance_min_m']>.0018
assert visual['passed'] and visual['payload_hashes']==audit['payload_hashes']
for sample in visual['samples']:assert Path(sample['path']).is_file()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
base,payload=ROOT/p['base'],ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};old_owned={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert old_owned<=owned
changed={n for n in old_owned if (payload/n).read_bytes()!=(base/n).read_bytes()};added=owned-old_owned;assert changed==set(audit['changed_resources']) and added==set(audit['added_resources']);assert p['hero_model']+'_c' in changed and len(changed)<=3
assert all(sha(payload/n)==h for n,h in audit['payload_hashes'].items())
parse=(ROOT/'reports/v93_full_parse.log').read_text();assert f'Processed {len(owned)} resources:' in parse;assert not any(s in parse.lower() for s in ('exception','failed to','error:'))
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'));missing=sorted({r+'_c' for n in owned for r in refs((payload/n).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v93_review.vpk').read_bytes()
for n in owned:assert read_entry(vpk,index[n])==(payload/n).read_bytes()
inputs,outputs=ROOT/'reports/v93_dmm_inputs.json',ROOT/'reports/v93_dmm_critical_check.json';inputs.write_text(json.dumps({'build93_packed':sorted(index)}));subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],cwd=ROOT,check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['build93_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
editor=json.loads((ROOT/'reports/cape_editor_test93.json').read_text());assert editor['passed']
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v93_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM - BUILD 93: LAYERED HEMS AND STURDY WAISTBAND
Replaces the three independent white flaps with a narrow white under-hem
following the blue cloth's real outline and weights. Opposite-wound lining
shares the blue geometry; a10mm extension forms the visible white layer.
Blue lower-shirt shape and animation paint tailored against the trousers.
Fray cards follow the actual blue hem, retaining the original opacity texture.
Closed6mm leather waistband uses a smooth profile and common waist skin;
hidden painted waist edge tucked underneath for contact without open gaps.
Flat leather normal removes the shirt-wrinkle shading. Existing thick folded
belt end re-seated over the adjusted shirt; shallow reflective gold retained.
User chose GEOMETRY/ANIMATION FOLDS FIRST. No new cloth simulation, controls,
guards or bones: ENTIRE PHYS block byte-identical to92. Cape geometry and
motion, upper outfit, hands/head and all facial expressions protected.
147 skeletal poses,23 renders, morph/editor/resource/CRC/archive checks.
This is baked skinning, not a new collision system or a guarantee for every
native animation. In-game movement/cloth still needs review. FPS unprofiled.
Disable older builds, fully quit Deadlock, import this ZIP and relaunch.
Use young_invoker_rem_build93.vpk if asked. Disable/restart to uninstall.
No automatic installation or publication. Valve assets; book strap adapted
from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build93.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build93.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build93.vpk','README.txt'] and z.read('young_invoker_rem_build93.vpk')==vpk.read_bytes()
runtime_zip=vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip,'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(runtime_zip) as z:assert z.testzip() is None and z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
report={'passed':True,'version':p['version'],'base_build':92,'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'visual_review':visual,'unchanged_build92_resources':len(old_owned)-len(changed),'added_resources':sorted(added),'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':sha(vpk),'modsite_zip':str(zipname),'modsite_zip_sha256':sha(zipname),'runtime_zip':str(runtime_zip),'runtime_zip_sha256':sha(runtime_zip),'older_builds_preserved':True,'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v93_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
