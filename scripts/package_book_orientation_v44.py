"""Package the one-model reading fix and rerun DMM's production warning check."""
import hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry
from audit_v13_mesh import load
p=json.loads((ROOT/'config/runtime_v44_plan.json').read_text());audit=json.loads((ROOT/'reports/v44_content_audit.json').read_text());pose=json.loads((ROOT/'reports/v44_pose_review.json').read_text());assert audit['passed'] and pose['passed'];assert load('v42_open_book.gltf')==load('v44_review_book.gltf')
payload=ROOT/p['payload'];base=ROOT/p['base'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==previous;changed={name for name in owned if (payload/name).read_bytes()!=(base/name).read_bytes()};assert changed=={p['hero_model']+'_c'}
assert not owned&{'scripts/abilities.vdata_c','scripts/heroes.vdata_c','scripts/generic_data.vdata_c'}
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);idx=entries(vpk);assert set(idx)==owned
for name in owned:assert read_entry(vpk,idx[name])==(payload/name).read_bytes(),name
inputs=ROOT/'reports/v44_dmm_predicate_inputs.json';inputs.write_text(json.dumps({'test44_packed':sorted(idx)}));result=ROOT/'reports/v44_dmm_critical_check.json';subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(result)],check=True,capture_output=True,text=True);detector=json.loads(result.read_text());assert detector['test44_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
def refs(blob):
    _,header,version,offset,count=struct.unpack_from('<IHHII',blob);assert header==12 and count<1000;out=[]
    for i in range(count):
        at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',blob,at)
        if tag!=b'RERL':continue
        start=at+4+rel;raw=blob[start:start+size];off,n=struct.unpack_from('<II',raw)
        for j in range(n):
            pos=off+j*16;_,relative=struct.unpack_from('<QI',raw,pos);begin=pos+8+relative;end=raw.index(0,begin);out.append(raw[begin:end].decode())
    return out
missing=sorted({r+'_c' for name in owned for r in refs((payload/name).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing,missing
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v44_vpk_verify.log').write_text(verify)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
report={'passed':True,'version':p['version'],'compiled_resources':len(owned),'changed_resources':sorted(changed),'unchanged_test43_resources':len(owned)-len(changed),'content_audit':audit,'compiled_pose_review':pose,'compiled_mesh_skin_preserved':True,'dmm_2_3_0_production_critical_predicate':detector,'missing_dependencies':missing,'vpk_crc_hash_and_zip_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'resources':resources,'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v44_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',vpk.with_suffix('.zip'));print('SHA256',report['vpk_sha256']);print('2290 resources; hero only changed; critical paths absent')
