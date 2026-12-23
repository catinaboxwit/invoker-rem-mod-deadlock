"""Package Build 90 capelet attachment clearance with resource/archive checks."""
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

p=json.loads((ROOT/'config/runtime_v90_plan.json').read_text());audit=json.loads((ROOT/'reports/v90_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v90_visual_review.json').read_text())
for key in ('passed','entire_physics_block_byte_exact89','all_cloth_guards_masks_masses_attraction_and_damping_byte_exact89','all_non_attachment_skin_weights_and_surfaces_preserved','capelet_surface_and_body_belt_geometry_preserved89','all_facial_morphs_preserved','no_added_vertices_or_triangles'):assert audit[key],key
assert visual['passed'] and audit['new_guards_or_simulation_work']==0
assert audit['sampled_capelet_penetrations']==0 and audit.get('all_upper_strand_sampled_penetrations',0)==0
base,payload=ROOT/p['base'],ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};old_owned={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}
assert owned==old_owned and len(owned)==2295
changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}
assert changed==set(audit['changed_resources'])=={p['hero_model']+'_c'}
assert all(sha(payload/n)==h for n,h in audit['payload_hashes'].items())
assert visual['payload_hashes']==audit['payload_hashes']
for sample in visual['samples']:assert Path(sample['path']).is_file()
parse=(ROOT/'reports/v90_full_parse.log').read_text();assert 'Processed 2295 resources:' in parse
assert not any(t in parse.lower() for t in ('exception','failed to','error:'))
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
missing=sorted({r+'_c' for n in owned for r in refs((payload/n).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk)
assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v90_review.vpk').read_bytes()
for n in owned:assert read_entry(vpk,index[n])==(payload/n).read_bytes()
inputs,outputs=ROOT/'reports/v90_dmm_inputs.json',ROOT/'reports/v90_dmm_critical_check.json';inputs.write_text(json.dumps({'build90_packed':sorted(index)}))
subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],cwd=ROOT,check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['build90_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v90_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM - BUILD 90: CAPELET ATTACHMENTS
Tucks the hidden upper attachment edges of both short/long strands beneath
capelet and blends their skinning to nearby existing capelet bones.
Fits the attachment surfaces against 63 sampled animation poses and checks
vertices, edge midpoints and triangle centers, including compiled byte weights.
The capelet, body/shirt/belt, hanging tips and non-attachment skinning retain89.
The ENTIRE PHYS block is byte-identical to successful89/88: no extra guards,
nodes, rods, forces or solver work. Vertex/triangle counts are unchanged.
Rear and oblique close-up renders checked. Skeletal previews do not execute
the native cloth solver; moving-cloth behavior still needs an in-game test.
Disable 89/older builds, close Deadlock, import this ZIP and restart.
Use young_invoker_rem_build90.vpk if asked. Disable/restart to uninstall.
No automatic installation/publication. Valve assets; book strap adapted
from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build90.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build90.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None and z.namelist()==['young_invoker_rem_build90.vpk','README.txt'];assert z.read('young_invoker_rem_build90.vpk')==vpk.read_bytes()
runtime_zip=vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip,'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(runtime_zip) as z:assert z.testzip() is None and z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
report={'passed':True,'version':p['version'],'base_build':89,'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'full_resource_parse_count':len(owned),'visual_review':visual,'unchanged_build89_resources':2294,'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':sha(vpk),'modsite_zip':str(zipname),'modsite_zip_sha256':sha(zipname),'runtime_zip':str(runtime_zip),'runtime_zip_sha256':sha(runtime_zip),'live_game_tested':False,'installed':False,'published':False}
(ROOT/'reports/v90_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
