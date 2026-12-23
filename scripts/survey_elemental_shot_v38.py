"""Extract Persona's actual ALL attack and fresh native Rem tracer references."""
import json,re,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from audit_installed_animation import entries,read_entry
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe';ref=ROOT/'assets/v38_reference';games={'dota':Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk'),'deadlock':Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')};indexes={g:entries(v) for g,v in games.items()};prefix='particles/units/heroes/hero_invoker_kid/invoker_kid_base_attack_all';jobs=[('dota',n) for n in indexes['dota'] if n.startswith(prefix) and n.endswith('.vpcf_c')]+[('deadlock','particles/weapon_fx/familiar/'+n+'.vpcf_c') for n in ('familiar_tracer','familiar_tracer_track','familiar_tracer_bullet','familiar_tracer_smoke','familiar_tracer_trail','familiar_tracer_impact')]
def extract(job):
 tag,n=job;file=ref/tag/n;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(read_entry(games[tag],indexes[tag][n]));subprocess.run([str(CLI),'-i',str(file),'-d','-o',str(file).removesuffix('_c')],stdout=subprocess.DEVNULL,check=True);d=parse_kv3(file.with_name(file.name.removesuffix('_c')).read_text());return {'game':tag,'path':n,'max_particles':d.get('m_nMaxParticles',1000),'default_life':d.get('m_flConstantLifespan',1.),'radius':d.get('m_flConstantRadius',5.),'children':d.get('m_Children',[]),'renderers':[r['_class'] for r in d.get('m_Renderers',[])],'operators':[r['_class'] for r in d.get('m_Operators',[])],'emission':[{k:v for k,v in e.items() if k in ('_class','m_flEmitRate','m_nParticlesToEmit','m_flEmissionDuration')} for e in d.get('m_Emitters',[])]}
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(extract,jobs))
(ROOT/'reports/v38_source_survey.json').write_text(json.dumps(rows,indent=2));print('EXTRACTED',len(rows),'particle references')
for row in rows:
 if row['game']=='dota':print(Path(row['path']).name,row['max_particles'],row['renderers'],row['emission'])
