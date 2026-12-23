"""Package the compiled88 collision correction with resource and archive checks."""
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
            pos=off+j*16;_,relative=struct.unpack_from('<QI',raw,pos);begin=pos+8+relative
            out.append(raw[begin:raw.index(0,begin)].decode())
    return out

p=json.loads((ROOT/'config/runtime_v88_plan.json').read_text());audit=json.loads((ROOT/'reports/v88_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v88_visual_review.json').read_text())
for key in ('passed','non_physics_resource_blocks_byte_exact87','all_dynamics_cages_positions_skinning_mass_attraction_exact_binary87','long_effective_collision_membership_and_guard_geometry_exact87','floor_exact87','all_existing_non_target_memberships_preserved'):assert audit[key],key
assert visual['passed'] and audit['short_initial_separator_contacts']==0
assert audit['new_short_only_body_boxes']==113 and audit['short_facing_separators_enabled']==30
base,payload=ROOT/p['base'],ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};old_owned={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}
assert owned==old_owned and len(owned)==2295
changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}
assert changed==set(audit['changed_resources'])=={p['hero_model']+'_c'}
assert all(sha(payload/n)==h for n,h in audit['payload_hashes'].items())
assert visual['payload_hashes']==audit['payload_hashes']
for sample in visual['samples']:assert Path(sample['path']).is_file()
parse=(ROOT/'reports/v88_full_parse.log').read_text();assert 'Processed 2295 resources:' in parse
assert not any(t in parse.lower() for t in ('exception','failed to','error:'))
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
missing=sorted({r+'_c' for n in owned for r in refs((payload/n).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk)
assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v88_review.vpk').read_bytes()
for n in owned:assert read_entry(vpk,index[n])==(payload/n).read_bytes()
inputs,outputs=ROOT/'reports/v88_dmm_inputs.json',ROOT/'reports/v88_dmm_critical_check.json';inputs.write_text(json.dumps({'build88_packed':sorted(index)}))
subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],cwd=ROOT,check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['build88_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v88_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM - BUILD 88: SHORT CAPE COLLISION CORRIDOR
Keeps Build 87's cloth-driven short strands and reduced animation attraction.
Replaces the short layer's oversized rear boxes/torso capsules with guards
fitted to the current shirt. Old guards remain unchanged for the long layer.
Enables short contact with 30 existing separators where there is room;
two remain long-only to avoid pinching against the shirt. Removes unintended
ribbon/collar participation in the short/long separators.
Visible geometry, positions, lengths, weights, materials, animations,
cloth masses/damping/attraction, long collision behavior and floor retain 87.
Compiled and archive checks pass. Native cloth stability needs an in-game test.
Disable 87/older builds, close Deadlock, import this ZIP and restart.
Use young_invoker_rem_build88.vpk if asked. Disable/restart to uninstall.
No automatic installation/publication. Valve assets; book strap adapted
from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build88.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build88.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None and z.namelist()==['young_invoker_rem_build88.vpk','README.txt'];assert z.read('young_invoker_rem_build88.vpk')==vpk.read_bytes()
runtime_zip=vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip,'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(runtime_zip) as z:assert z.testzip() is None and z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
report={'passed':True,'version':p['version'],'base_build':87,'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'full_resource_parse_count':len(owned),'visual_review':visual,'unchanged_build87_resources':2294,'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':sha(vpk),'modsite_zip':str(zipname),'modsite_zip_sha256':sha(zipname),'runtime_zip':str(runtime_zip),'runtime_zip_sha256':sha(runtime_zip),'live_game_tested':False,'installed':False,'published':False}
(ROOT/'reports/v88_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
