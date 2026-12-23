"""Package the checked closed-book, held-orb and original dragon-helper experiment."""
import hashlib,json,re,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from package_dmm import pack
from audit_installed_animation import entries,read_entry
plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());PAYLOAD=ROOT/'staging/v18_compiled';BASE=ROOT/plan['base'];CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
audit=json.loads((ROOT/'reports/v18_content_audit.json').read_text());source_pose=json.loads((ROOT/'reports/v18_helper_source_pose_audit.json').read_text());assert audit['passed'] and source_pose['passed']
staged=json.loads((ROOT/'reports/v18_staged_resources.json').read_text());owned=set(staged['resources']);base={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')}
assert len(owned)==121 and {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')}==owned
for n in staged['base_unchanged']:assert (BASE/n).read_bytes()==(PAYLOAD/n).read_bytes(),n
for n in owned-base:
 assert not n.endswith('.vdata_c') and not n.startswith('materials/default/'),n
 if n.endswith('.vnmskel_c'):assert n==plan['helper_skeleton']+'_c',n
assert (BASE/'models/heroes_wip/familiar/clips/shoot_idle.vnmclip_c').read_bytes()==(PAYLOAD/'models/heroes_wip/familiar/clips/shoot_idle.vnmclip_c').read_bytes()
loose_original=parse_kv3((ROOT/'assets/v18_reference/stock_loose_pillow/familiar_pillow.vmdl').read_text())['rootNode']['children']
loose_source=parse_kv3((Path(plan['content'])/plan['loose_book_model']).read_text())['rootNode']['children']
assert [n for n in loose_original if n['_class']!='RenderMeshList']==[n for n in loose_source if n['_class']!='RenderMeshList']
stock=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))
def refs(name):
 raw=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/name)],encoding='utf8')
 return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:deps=dict(zip(sorted(owned),pool.map(refs,sorted(owned))))
missing={r+'_c' for rows in deps.values() for r in rows if r+'_c' not in owned and (r+'_c').lower() not in stock};assert not missing,missing
vpk=ROOT/'dist'/('young_invoker_rem_'+plan['version']+'.vpk');resources=pack(PAYLOAD,vpk)
assert vpk.read_bytes()==(ROOT/'reports/v18_review.vpk').read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify
(ROOT/'reports/v18_vpk_verify.log').write_text(verify);index=entries(vpk)
for n in owned:assert read_entry(vpk,index[n])==(PAYLOAD/n).read_bytes(),n
report={'passed':True,'version':plan['version'],'resources':resources,'compiled_resources':len(resources),
 'unchanged_base_resources':len(staged['base_unchanged']),'changed_or_added_resources':staged['changed_or_added'],
 'content_audit':audit,'original_dragon_skinning_audit':source_pose,
 'book_geometry_reference':'Rem & Relaxation, user-identified addons/pak12_dir.vpk; native suitcase mesh binding retained',
 'loose_book_stock_attachments_hitboxes_skeleton_preserved':True,'missing_dependencies':[],
 'hero_sampling_skeleton_override':False,'gameplay_data_overrides':False,
 'live_game_tested':False,'native_physics_executed_offline':False,'published':False,
 'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest()}
(ROOT/'reports/v18_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ('resources','content_audit','original_dragon_skinning_audit','changed_or_added_resources')},indent=2));print('PACKAGED',vpk.with_suffix('.zip'))
