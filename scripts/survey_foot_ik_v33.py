"""Capture the actual late IK targets and identify the shared core-data edit."""
import json,hashlib
from pathlib import Path
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
from inspect_secondary_motion import read
pak=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk');idx=entries(pak);name='animgraphs/animgraph2/hero/hero.vnmgraph+familiar.vnmgraph_c';path=ROOT/'assets/v33_reference'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(read_entry(pak,idx[name]));data=read(path,'DATA')
def walk(v):
 if isinstance(v,dict):
  yield v
  for x in v.values():yield from walk(x)
 elif isinstance(v,list):
  for x in v:yield from walk(x)
nodes=[n for n in walk(data) if n.get('_class')=='CNmTwoBoneIKNode::CDefinition' and n.get('m_effectorBoneID','').startswith('ankle_')];allnodes={n['m_nNodeIdx']:n for n in walk(data) if 'm_nNodeIdx' in n};rows=[{'solver':n,'target_node':allnodes[n['m_nEffectorTargetNodeIdx']]} for n in nodes];assert len(rows)==2
installed=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\addons\pak12_dir.vpk');test=ROOT/'dist/young_invoker_rem_0.1.0-runtime-test.32-persona-posture.vpk';ability='scripts/abilities.vdata_c';snapshot=ROOT/'assets/v31_reference'/ability;report={'current_native_foot_ik':rows,'installed_test32_matches_authored_package':installed.is_file() and installed.read_bytes()==test.read_bytes(),'core_data_paths':[p.relative_to(ROOT/'staging/v31_compiled').as_posix() for p in (ROOT/'staging/v31_compiled/scripts').rglob('*') if p.is_file()],'ability_source_snapshot_matches_current_vanilla':snapshot.read_bytes()==read_entry(pak,idx[ability]),'ability_edit_fields':json.loads((ROOT/'config/v31_projectile_audio.json').read_text())['native_ability_patch']['fields']};(ROOT/'reports/v33_foot_ik_diagnosis.json').write_text(json.dumps(report,indent=2));print(json.dumps({'ik_targets':[r['target_node']['m_value']['m_boneID'] for r in rows],'installed_test32_matches':report['installed_test32_matches_authored_package'],'core_paths':report['core_data_paths'],'ability_snapshot_current':report['ability_source_snapshot_matches_current_vanilla']},indent=2))
