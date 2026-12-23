"""Package selectable stock-soul / legacy global-Octarine variants of98.

No hero-specific routing is claimed: the normal variant omits shared soul
overrides, leaving current game/other-mod resources to load normally.
"""
import argparse,copy,hashlib,json,shutil,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from package_dmm import pack
from audit_installed_animation import entries,read_entry

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def refs(raw):
 _,_,_,offset,count=struct.unpack_from('<IHHII',raw);result=[]
 for i in range(count):
  at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',raw,at)
  if tag!=b'RERL':continue
  b=raw[at+4+rel:at+4+rel+size];off,num=struct.unpack_from('<II',b)
  for j in range(num):
   at=off+j*16;_,rel=struct.unpack_from('<QI',b,at);start=at+8+rel;result.append(b[start:b.index(0,start)].decode()+'_c')
 return result
parser=argparse.ArgumentParser();parser.add_argument('--include-global',action='store_true');args=parser.parse_args()
p98=json.loads((ROOT/'config/runtime_v98_plan.json').read_text());base=ROOT/p98['payload'];out=ROOT/'reports/build99';out.mkdir(exist_ok=True);site=ROOT/'dist/mod-site';hero=p98['hero_model']+'_c';oldreport=json.loads((ROOT/'reports/v98_package_audit.json').read_text());assert sha(Path(oldreport['modsite_zip']))==oldreport['modsite_zip_sha256']
shared={'models/props_gameplay/soul_container/soul_container.vmdl_c',*[n+'_c' for n in p98['core_color_particles']]};assert len(shared)==9 and all((base/n).is_file() for n in shared)
stockpaths=[Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'),Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk')];stock=set().union(*(set(entries(f)) for f in stockpaths))
variants=[('no_custom_soul_container','Invoker - no custom soul container',shared)]
if args.include_global:variants.append(('octarine_all_heroes','Invoker - Octarine (all heroes)',set()))
results=[]
for variant,label,remove in variants:
 payload=ROOT/f'staging/v99_{variant}_compiled';shutil.copytree(base,payload,dirs_exist_ok=True);removed=set(remove)
 # Private core assets are dead after the shared model/effect references go.
 private={f.relative_to(base).as_posix() for f in base.rglob('*_c') if 'octarine' in f.relative_to(base).as_posix().lower()}
 if remove:
  incoming={r for f in base.rglob('*_c') if f.relative_to(base).as_posix() not in removed|private for r in refs(f.read_bytes())};removed.update(n for n in private if n not in incoming)
 for n in removed:
  target=(payload/n).resolve();assert target.is_relative_to(payload.resolve()) and target.suffix.endswith('_c');target.unlink(missing_ok=True)
 owned={f.relative_to(payload).as_posix() for f in payload.rglob('*_c')};base_owned={f.relative_to(base).as_posix() for f in base.rglob('*_c')};assert base_owned-owned==removed;assert owned<=base_owned
 assert all((payload/n).read_bytes()==(base/n).read_bytes() for n in owned);assert (payload/hero).read_bytes()==(base/hero).read_bytes()
 if remove:assert not owned&shared and not any(n.startswith('particles/generic/holding_gold_') for n in owned)
 missing=sorted({r for n in owned for r in refs((payload/n).read_bytes()) if r not in owned|stock})
 assert not missing, f'Unresolved dependencies in {variant}: {missing}'
 vpk_name=f'young_invoker_rem_build99_{variant}.vpk';vpk=ROOT/'dist'/vpk_name;resources=pack(payload,vpk);index=entries(vpk);assert set(index)==owned
 for n in owned:assert read_entry(vpk,index[n])==(payload/n).read_bytes()
 verify=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(out/f'{variant}_vpk_verify.log').write_text(verify)
 scope=('Uses the game\'s normal soul container and soul effects. Contains no shared\nsoul model or holding-gold effect overrides; this also allows another soul\nmod to supply those visuals. Rem model, cape, book, voices and elemental hand\norbs/projectile effects are retained byte-for-byte from98.\n' if remove else 'OPTIONAL LEGACY GLOBAL EFFECT. The Octarine soul-container model and purple\nsoul effects apply to ALL HEROES, not only Rem. This is not a Rem-only fix.\nAll compiled resources match98 exactly.\n')
 readme=('YOUNG INVOKER FOR REM - BUILD 99\nVariant: '+label+'\n\n'+scope+'\nSelect ONE full Invoker variant in Manage Files, never both. Disable older\nInvoker builds, close Deadlock, switch variant, and relaunch fully. Both\narchives include the complete character mod and overlapping resource paths.\nUpload the ZIPs as separate download files on the SAME mod submission to\nmake them available through the manager file/variant picker; uploading is\nnot performed by this script. Local imports alone do not edit a remote page.\n\nNo tested Rem-only selector exists for this shared soul resource in this\nasset-only setup. Omitting the overrides removes the cross-hero change.\nNo gameplay tables, scripts or executables are changed. Existing opening-\ntransition and native cloth/performance validation limitations carry over.\nValve assets; book strap adapted from Rem & Relaxation.\n').replace('\n','\r\n').encode('utf8')
 zipname=site/f'Young_Invoker_for_Rem_0.1.0_Build99_{variant.title().replace("_", "_")}.zip'
 with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,vpk_name);z.writestr('README.txt',readme)
 with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==[vpk_name,'README.txt'] and z.read(vpk_name)==vpk.read_bytes()
 row={'passed':True,'build':99,'base_build':98,'variant':variant,'label':label,'payload':str(payload),'resources':len(owned),'resource_manifest':resources,'removed_resources':sorted(removed),'retained_resources_byte_identical98':True,'hero_model_and_physics_byte_identical98':True,'shared_soul_overrides_absent':bool(remove),'custom_soul_scope':'none' if remove else 'global_all_heroes','rem_only_scope_implemented':False,'missing_dependencies_against_current_game':missing,'vpk':str(vpk),'vpk_sha256':sha(vpk),'modsite_zip':str(zipname),'modsite_zip_sha256':sha(zipname),'crc_and_zip_readback_verified':True,'installed':False,'published':False}
 (ROOT/f'reports/v99_{variant}_package_audit.json').write_text(json.dumps(row,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(row,indent=2));results.append({k:v for k,v in row.items() if k!='resource_manifest'});print('PACKAGED99',label,zipname.name,'missing dependencies',len(missing),flush=True)
assert sha(Path(oldreport['modsite_zip']))==oldreport['modsite_zip_sha256'];(out/'variants.json').write_text(json.dumps({'default_variant':'no_custom_soul_container','base_build98_preserved':True,'variants':results,'files_not_uploaded':True},indent=2));print('VARIANTS99 COMPLETE',flush=True)
