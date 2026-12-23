"""Pack the audited clothing-weight candidate, retaining Build.45's helper fix."""
import hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry

p=json.loads((ROOT/'config/runtime_v51_plan.json').read_text());audit=json.loads((ROOT/'reports/v51_content_audit.json').read_text());visual=json.loads((ROOT/'reports/v51_visual_review.json').read_text());assert audit['passed'] and visual['passed'];base=ROOT/p['base'];payload=ROOT/p['payload'];owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};assert owned=={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert {n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()}=={p['hero_model']+'_c','models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'}
cfg=json.loads((ROOT/'config/v51_layers.json').read_text());assert cfg['cloth_dimension_fit']['edge_ratio_min']>.95 and cfg['cloth_dimension_fit']['edge_ratio_max']<1.05
contacts=json.loads((ROOT/'reports/v51_belt_contacts.json').read_text());assert contacts['sum_crossing_triangles']['hanging_ends']==0
parse=(ROOT/'reports/v51_full_parse.log').read_text();assert 'Processed 2290 resources:' in parse and not any(t in parse.lower() for t in ('exception','failed to','error:'))
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))|entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
def refs(blob):
    _,header,version,offset,count=struct.unpack_from('<IHHII',blob);assert header==12;out=[]
    for i in range(count):
        at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',blob,at)
        if tag!=b'RERL':continue
        start=at+4+rel;raw=blob[start:start+size];off,n=struct.unpack_from('<II',raw)
        for j in range(n):
            pos=off+j*16;_,relative=struct.unpack_from('<QI',raw,pos);begin=pos+8+relative;end=raw.index(0,begin);out.append(raw[begin:end].decode())
    return out
missing=sorted({r+'_c' for name in owned for r in refs((payload/name).read_bytes()) if r+'_c' not in owned and (r+'_c').lower() not in stock});assert not missing
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned and vpk.read_bytes()==(ROOT/'reports/v51_review.vpk').read_bytes()
for name in owned:assert read_entry(vpk,index[name])==(payload/name).read_bytes()
inputs=ROOT/'reports/v51_dmm_inputs.json';inputs.write_text(json.dumps({'test51_packed':sorted(index)}));outputs=ROOT/'reports/v51_dmm_critical_check.json';subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputs),str(outputs)],check=True,capture_output=True,text=True);detector=json.loads(outputs.read_text());assert detector['test51_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v51_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 51 (cape layers and hanging belt ends test)

INSTALL - DEADLOCK MOD MANAGER
1. Fully close Deadlock.
2. Disable older Invoker versions and other Rem replacement mods.
3. Add this ZIP as a new local mod and enable it.
4. Launch Deadlock with mods enabled and select Rem.

If a VPK is requested, extract this ZIP and choose
young_invoker_rem_build51.vpk. Rem & Relaxation is not required.
To remove the mod, disable it and fully restart Deadlock.

BUILD 51
- Tucks long cape panel roots under the shoulder drape and makes their
  animated goals follow the shoulder frame. Character animations and
  original skeleton hierarchy are retained.
- Adds cape-only native collision guards for the shoulder and center
  layers; sleeves and other cloth cannot contact these new guards.
- Fits the center panel goals behind the center tails and gives the tails
  a tapered layer offset. ARAP and original-edge constraints keep the
  source fabric dimensions within 5 percent while refitting the folds.
- Restrains the inner panel edges to reduce folding through the center.
- Removes obsolete long-cape bone influences from the shoulder drape.
- Moves the original hanging leather sections, including trim, into the
  separate belt mesh and fits them outside the shirt and trousers in
  sampled moving poses. The accepted Build 50 belt loop stays unchanged.
- Preserves sleeve tuning, book opening, orbs, neck, voices, projectiles
  and helper graph correction.

TESTING
This is an IN-GAME TEST CANDIDATE. Inspect the shoulder rim from the back
and both sides while idle, running, turning, crouching and casting.
Watch the inner cape edges and center tails; check the hanging belt end
against the shirt and trousers. Check the book-reading idle too.
Previews use Blender and an offline cloth approximation, not Valve's
native solver. Residual offline contacts may remain; do not treat this
as a guarantee that all cape poses are clipping-free.

The new hanging ends have no triangle crossings in 24 sampled compiled
poses against the shirt and trousers. The accepted belt loop is retained;
the raw pose test still reports contacts involving that existing loop.
All resources parse, protected animation and metadata checks pass, and
the package passes dependency, VPK/ZIP integrity and DMM critical checks.
The earlier intro-hang report remains unconfirmed.

NOTES / CREDITS
The shared Octarine soul-container replacement affects other heroes.
Subtitles retain Rem's dialogue; some shared hit/whiz sounds stay stock.
No critical global ability, hero or generic-data tables are included.
Dota 2 / Deadlock assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build51.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build51.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build51.vpk','README.txt'] and z.read('young_invoker_rem_build51.vpk')==vpk.read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
report={'passed':True,'version':p['version'],'compiled_resources':len(owned),'resources':resources,'content_audit':audit,'cloth_dimension_fit':cfg['cloth_dimension_fit'],'compiled_belt_contact_samples':contacts,'cape_layer_contact_samples':json.loads((ROOT/'reports/v51_layer_contacts.json').read_text()),'full_resource_parse_count':2290,'visual_review':visual,'unchanged_build50_resources':len(owned)-2,'missing_dependencies':missing,'dmm_critical_check':detector,'vpk_crc_and_zip_integrity_verified':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'modsite_zip':str(zipname),'modsite_zip_sha256':hashlib.sha256(zipname.read_bytes()).hexdigest(),'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v51_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('VPK SHA256',report['vpk_sha256'])
