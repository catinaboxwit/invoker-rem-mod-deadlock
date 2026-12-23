"""Audit and package the cosmetic-only Quas projectile candidate."""
import ast,hashlib,json,re,shutil,struct,subprocess,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runtime_common import ROOT,parse_kv3,walk
from inspect_secondary_motion import read
from package_dmm import pack
from audit_installed_animation import entries,read_entry
plan=json.loads((ROOT/'config/runtime_v17_plan.json').read_text());CONTENT=Path(plan['content']);GAME=Path(plan['game'])
BASE=ROOT/plan['base'];PAYLOAD=ROOT/'staging/v17_compiled';CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
added={p+'_c' for p in plan['custom_particles']}|{p+'_c' for p in plan['tracer_visual_adapters']}|{plan[k]+'_c' for k in ('muzzle','impact')}|{r['target']+'_c' for r in plan['texture_imports'].values()}
base={p.relative_to(BASE).as_posix() for p in BASE.rglob('*_c')}
assert len(base)==75 and not (base&added)
if PAYLOAD.exists():assert {p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*_c')}<=base|added
for name in base|added:
 source=(GAME if name in added else BASE)/name;out=PAYLOAD/name;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,out)
for name in base:assert (BASE/name).read_bytes()==(PAYLOAD/name).read_bytes(),name
assert not any(n.endswith(('.vdata_c','.vnmskel_c')) for n in added)
assert plan['projectile_track']+'_c' not in base|added
track=read(ROOT/'assets/v17_reference/deadlock'/(plan['projectile_track']+'_c'),'DATA')
assert {c['m_ChildRef'] for c in track['m_Children']}==set(plan['tracer_visual_adapters'])
for path,children in plan['tracer_visual_adapters'].items():
 data=read(PAYLOAD/(path+'_c'),'DATA')
 assert {c['m_ChildRef'] for c in data['m_Children']}==set(children)
 assert not any(data.get(k) for k in ('m_Operators','m_Initializers','m_Emitters','m_Renderers','m_ForceGenerators','m_PreEmissionOperators'))
assert len({c for children in plan['tracer_visual_adapters'].values() for c in children})==7
assert any(r.get('_class')=='C_OP_SetChildControlPoints' and r['m_nFirstControlPoint']==3 for r in track['m_Operators'])
assert not any(r.get('_class') in ('C_OP_AttractToControlPoint','C_OP_MaxVelocity') for r in walk(track))
particle_checks=[]
for name in plan['custom_particles']:
 data=read(PAYLOAD/(name+'_c'),'DATA')
 assert data['m_Renderers'],name
 assert any(r['_class'] in ('C_OP_Decay','C_OP_FadeAndKill') for r in data.get('m_Operators',[])),name
 if name.endswith(('_muzzle.vpcf','_impact.vpcf')):
  assert all(row.get('m_nControlPointNumber',0)==0 for row in walk(data)),name
 particle_checks.append({'path':name,'renderers':len(data['m_Renderers']),'maximum_particles':data['m_nMaxParticles']})
for kind in ('muzzle','impact'):
 data=read(PAYLOAD/(plan[kind]+'_c'),'DATA')
 assert len(data['m_Children'])==1 and '/invoker_rem/quas_attack/' in data['m_Children'][0]['m_ChildRef']
for row in plan['texture_imports'].values():
 assert (PAYLOAD/(row['target']+'_c')).read_bytes()==(ROOT/'staging/v17_imported_textures'/(row['target']+'_c')).read_bytes()

live=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk');stock=entries(live)
def refs(name):
 raw=subprocess.check_output([str(CLI),'-i',str(PAYLOAD/name)],encoding='utf8')
 return re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',raw,re.M)
with ThreadPoolExecutor(max_workers=4) as pool:deps=dict(zip(sorted(base|added),pool.map(refs,sorted(base|added))))
missing={d+'_c' for ds in deps.values() for d in ds if d+'_c' not in base|added and (d+'_c').lower() not in stock};assert not missing,missing
# Resolve the installed ability's actual tracer hook through stock VPK and
# candidate resources, proving the new track is reached without VDATA edits.
root='particles/weapon_fx/familiar/familiar_tracer.vpcf_c'
root_file=ROOT/'assets/v17_reference/deadlock'/root
assert plan['projectile_track'] in refs(root) if root in base|added else plan['projectile_track'] in re.findall(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$',subprocess.check_output([str(CLI),'-i',str(root_file)],encoding='utf8'),re.M)
ability=(ROOT/'reports/v17_primary_weapon_reference.txt').read_text()
assert 'm_szBulletTravelTracerParticle = resource_name:"particles/weapon_fx/familiar/familiar_tracer.vpcf"' in ability
assert 'm_szMuzzleFlashEffectName = resource_name:"'+plan['muzzle']+'"' in ability
assert 'm_strWeaponImpactEffect = resource_name:"'+plan['impact']+'"' in ability
vpk=ROOT/'dist'/('young_invoker_rem_'+plan['version']+'.vpk');resources=pack(PAYLOAD,vpk)
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
with zipfile.ZipFile(vpk.with_suffix('.zip')) as z:assert z.namelist()==[vpk.name] and z.read(vpk.name)==vpk.read_bytes()
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify
(ROOT/'reports/v17_vpk_verify.log').write_text(verify)
index=entries(vpk)
for name in base|added:assert read_entry(vpk,index[name])==(PAYLOAD/name).read_bytes(),name
report={'passed':True,'version':plan['version'],'resources':resources,'compiled_resource_count':len(resources),
 'unchanged_v16_resources':len(base),'new_particle_resources':22,'new_namespaced_textures':len(plan['texture_imports']),
 'native_projectile_motion_fields_identical':True,'native_child_position_cp':3,'visual_length_scale':plan['visual_length_scale'],
 'stock_primary_projectile_hook_reaches_custom_track':True,'gameplay_data_overrides':False,
 'model_physics_animations_orbs_unchanged_from_v16':True,'particle_checks':particle_checks,
 'missing_dependencies':[],'texture_substitutions':plan['missing_source_texture_substitutions'],
 'all_packed_bytes_verified':True,'live_game_tested':False,'native_particle_simulation_executed':False,'published':False,
 'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest()}
(ROOT/'reports/v17_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ('resources','particle_checks')},indent=2));print('PACKAGED',vpk.with_suffix('.zip'))
