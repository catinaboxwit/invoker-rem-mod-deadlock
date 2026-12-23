"""Read-only game/package investigation. Writes evidence only under reports/."""
import hashlib, json, struct, zipfile
from datetime import datetime, timezone
from pathlib import Path
from audit_installed_animation import entries, read_entry

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/cape_investigation'
OUT.mkdir(exist_ok=True)
GAME = Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game')
HERO = 'models/heroes_wip/familiar/familiar_wip.vmdl_c'
sha = lambda b: hashlib.sha256(b).hexdigest()

def blocks(blob):
    _, _, _, offset, count = struct.unpack_from('<IHHII', blob)
    result = []
    for i in range(count):
        at = 8 + offset + 12*i
        tag, rel, size = struct.unpack_from('<4sII', blob, at)
        result.append((tag.decode(), blob[at+4+rel:at+4+rel+size]))
    return result

def references(blob):
    result = []
    for tag, data in blocks(blob):
        if tag != 'RERL': continue
        off, count = struct.unpack_from('<II', data)
        for i in range(count):
            pos = off + 16*i
            rel = struct.unpack_from('<I', data, pos+8)[0]
            start = pos+8+rel
            result.append(data[start:data.index(0, start)].decode())
    return result

versions = {}
hero_blobs = {}
indices = {}
for build in range(43, 60):
    plan = json.loads((ROOT/f'config/runtime_v{build}_plan.json').read_text())
    vpk = ROOT/'dist'/('young_invoker_rem_'+plan['version']+'.vpk')
    index = entries(vpk)
    indices[build] = index
    blob = read_entry(vpk, index[HERO])
    hero_blobs[build] = blob
    h = sha(vpk.read_bytes())
    packages = [vpk.with_suffix('.zip')]
    if build >= 44: packages.append(ROOT/f'dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build{build}.zip')
    ziprows = []
    for path in packages:
        with zipfile.ZipFile(path) as z:
            vpks = [n for n in z.namelist() if n.endswith('.vpk')]
            ziprows.append({'file':str(path), 'members':z.namelist(), 'crc_error':z.testzip(),
                            'vpk_matches_dist': len(vpks)==1 and sha(z.read(vpks[0]))==h})
    # Archive indices must be inline, rather than pointing at external VPK chunks.
    versions[build] = {'vpk':str(vpk), 'sha256':h, 'hero_sha256':sha(blob),
        'hero_blocks':[{'tag':tag,'sha256':sha(data),'bytes':len(data)} for tag,data in blocks(blob)],
        'resource_count':len(index), 'external_archive_indices':sorted({r[0] for r in index.values()}-{0x7fff}),
        'all_packed_resources_match_staging':all(read_entry(vpk,r)==(ROOT/f'staging/v{build}_compiled'/n).read_bytes() for n,r in index.items()),
        'packages':ziprows}
    if build in (43,44,45,46,56,57,58,59):
        (OUT/f'hero_build{build}.vmdl_c').write_bytes(blob)

deltas = {}
for a,b in [(43,44),(44,45),(45,46),(55,56),(56,57),(57,58),(58,59)]:
    pa,pb=Path(versions[a]['vpk']),Path(versions[b]['vpk'])
    ia,ib=indices[a],indices[b]
    changed=[n for n in ia.keys() & ib.keys() if read_entry(pa,ia[n])!=read_entry(pb,ib[n])]
    deltas[f'{a}->{b}']={'changed':sorted(changed),'added':sorted(ib.keys()-ia.keys()),'removed':sorted(ia.keys()-ib.keys())}

meta=json.loads((GAME/'citadel/addons/.dmm.json').read_text())
owners={name:{'id':mid,**m} for mid,m in meta['mods'].items() for name in m.get('currentVpks',[])}
installed=[]
inventory={}
for p in (GAME/'citadel/addons').glob('*.vpk'):
    index=entries(p); inventory[p.name]=index
    overlaps=sorted(index.keys() & indices[43].keys())
    if not overlaps: continue
    owner=owners.get(p.name)
    row={'file':str(p), 'managed_active':owner is not None,'owner':owner,'overlap_with_build43_count':len(overlaps)}
    if HERO in index:
        blob=read_entry(p,index[HERO]); h=sha(p.read_bytes())
        row.update(vpk_sha256=h, exact_package_matches=[b for b,v in versions.items() if v['sha256']==h],
                   hero_sha256=sha(blob), hero_matches=[b for b,x in hero_blobs.items() if x==blob],
                   hero_blocks=[{'tag':t,'sha256':sha(d)} for t,d in blocks(blob)])
        (OUT/('installed_'+p.stem+'_hero.vmdl_c')).write_bytes(blob)
    else: row['overlapping_paths']=overlaps
    installed.append(row)

stock_archives=[GAME/'citadel/pak01_dir.vpk',GAME/'core/pak01_dir.vpk']
stock_indices=[entries(p) for p in stock_archives]
dependency_audit={}
for build in (43,44,45,46,59):
    p=Path(versions[build]['vpk']);index=indices[build]; refs={n:references(read_entry(p,r)) for n,r in index.items()}
    required={r+'_c' for rs in refs.values() for r in rs}
    external=required-index.keys()
    available=stock_indices[0].keys() | stock_indices[1].keys()
    dependency_audit[build]={'absolute_or_parent_paths':sorted(r for r in required if ':' in r or '..' in r.split('/') or r.startswith('/')),
        'missing_from_package_and_stock':sorted(required-index.keys()-available),
        'stock_resource_dependencies':sorted(external),
        'other_active_mod_dependency_overrides':{n:[f for f,ix in inventory.items() if f in owners and n in ix and HERO not in ix] for n in sorted(external) if any(f in owners and n in ix and HERO not in ix for f,ix in inventory.items())}}

loose=[]
for base in [GAME/'citadel/models',GAME/'citadel/addons/models',GAME/'core/models',GAME/'citadel/dmm_localization_default/models']:
    if base.exists():
        loose.extend(str(p) for p in base.rglob('*') if p.is_file() and ('familiar' in str(p).lower() or 'invoker' in str(p).lower()))
report={'timestamp_utc':datetime.now(timezone.utc).isoformat(),'game_and_manager_modified':False,
        'builds':versions,'package_resource_deltas':deltas,'installed_overlaps':installed,
        'dependency_resolution':dependency_audit,'loose_hero_candidates':loose,
        'gameinfo_external_workspace_reference': 'c:\\dev' in (GAME/'citadel/gameinfo.gi').read_text().lower()}
(OUT/'installation_and_packages.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'deltas':deltas,'installed':[{k:v for k,v in row.items() if k not in ('hero_blocks','overlapping_paths')} for row in installed],'zip_and_staging_checks':all(v['all_packed_resources_match_staging'] and all(z['vpk_matches_dist'] and z['crc_error'] is None for z in v['packages']) for v in versions.values()),
 'dependency_summary':{b:{k:v for k,v in d.items() if k!='stock_resource_dependencies'} for b,d in dependency_audit.items()},'loose':loose},indent=2))
