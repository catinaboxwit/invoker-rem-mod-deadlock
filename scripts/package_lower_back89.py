"""Package Build 89 baked lower-back clearance with resource/archive checks."""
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

p=json.loads((ROOT/'config/runtime_v89_plan.json').read_text());audit=json.loads((ROOT/'reports/v89_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v89_visual_review.json').read_text())
for key in ('passed','entire_physics_block_byte_exact88','all_cloth_guards_masks_masses_attraction_and_damping_byte_exact88','all_topology_uvs_and_skin_weights_unchanged','no_added_vertices_or_triangles','all_source_and_decoded_facial_morphs_preserved','cape_geometry_and_weights_unchanged'):assert audit[key],key
assert visual['passed'] and audit['new_simulation_work']==0
base,payload=ROOT/p['base'],ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};old_owned={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}
assert owned==old_owned and len(owned)==2295
changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}
assert changed==set(audit['changed_resources'])=={p['hero_model']+'_c'}
assert all(sha(payload/n)==h for n,h in audit['payload_hashes'].items())
assert visual['payload_hashes']==audit['payload_hashes']
for sample in visual['samples']:assert Path(sample['path']).is_file()
parse=(ROOT/'reports/v89_full_parse.log').read_text();assert 'Processed 2295 resources:' in parse
assert not any(t in parse.lower() for t in ('exception','failed to','error:'))
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
missing=sorted({r+'_c' for n in owned for r in refs((payload/n).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk)
assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v89_review.vpk').read_bytes()
for n in owned:assert read_entry(vpk,index[n])==(payload/n).read_bytes()
inputs,outputs=ROOT/'reports/v89_dmm_inputs.json',ROOT/'reports/v89_dmm_critical_check.json';inputs.write_text(json.dumps({'build89_packed':sorted(index)}))
subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],cwd=ROOT,check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['build89_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v89_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM - BUILD 89: LOWER SHIRT / REAR BELT CLEARANCE
Adds a smooth baked recess, up to 4.5 cm, to the hidden lower rear shirt
and matching leather belt. Front buckle and hanging belt ends are unchanged.
Cape mesh, placement, lengths, skin weights and textures remain unchanged.
The ENTIRE PHYS block is byte-identical to the user-confirmed Build 88.
No new guards, simulation nodes, rods, triangles, vertices or runtime
corrective deformation. Existing collision settings and motion are preserved.
Compiled geometry/pose/archive checks pass. Native moving-cloth clearance
still needs an in-game test; skeletal previews do not simulate cloth.
Disable 88/older builds, close Deadlock, import this ZIP and restart.
Use young_invoker_rem_build89.vpk if asked. Disable/restart to uninstall.
No automatic installation/publication. Valve assets; book strap adapted
from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build89.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build89.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:
    assert z.testzip() is None and z.namelist()==['young_invoker_rem_build89.vpk','README.txt'];assert z.read('young_invoker_rem_build89.vpk')==vpk.read_bytes()
runtime_zip=vpk.with_suffix('.zip')
with zipfile.ZipFile(runtime_zip,'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(runtime_zip) as z:assert z.testzip() is None and z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
report={'passed':True,'version':p['version'],'base_build':88,'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'full_resource_parse_count':len(owned),'visual_review':visual,'unchanged_build88_resources':2294,'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':sha(vpk),'modsite_zip':str(zipname),'modsite_zip_sha256':sha(zipname),'runtime_zip':str(runtime_zip),'runtime_zip_sha256':sha(runtime_zip),'live_game_tested':False,'installed':False,'published':False}
(ROOT/'reports/v89_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
