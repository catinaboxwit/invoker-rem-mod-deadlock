"""Check helper overrides, preserved graph/attachments and attached visibility."""
import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3
addon=Path(r'C:\dev\tools\Reduced_CSDK_13\game\citadel_addons\invoker_rem');rows=json.loads((ROOT/'config/runtime_helper.json').read_text());report=[]
for row in rows:
    raw=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(addon/row['override']),'-b','DATA'],encoding='utf-8')
    body=raw.split('--- Data for block "DATA" ---')[1];data=parse_kv3(re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),body,flags=re.S))
    mesh=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(addon/row['override']),'-b','MDAT'],encoding='utf-8')
    assert mesh.count('m_material =')==3
    materials=mesh
    assert all('sprite_'+name in materials for name in ('quas','wex','exort')),materials
    masks=data['m_refMeshGroupMasks'];default=data['m_nDefaultMeshGroupMask']
    visible=any(default&mask for mask in masks)
    assert visible is not row['hidden'],(row,default,masks)
    if row['variant']=='npc':assert data['m_animGraph2Refs'] and data['m_vecNmSkeletonRefs']
    report.append({'variant':row['variant'],'materials':'Quas/Wex/Exort','default_visible':visible,'default_mask':default,'mesh_masks':masks})
hero=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(addon/'models/heroes_wip/familiar/familiar_wip.vmdl_c'),'-b','MDAT'],encoding='utf-8')
assert hero.count('m_material =')==6 and 'invoker_sprite_' not in hero
out={'passed':True,'helpers':report,'hero_orb_meshes_removed':True,'game_tested':False};(ROOT/'reports/v6_helper_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
