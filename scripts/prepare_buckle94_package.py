"""Use established package verification with94's narrow geometry scope."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
text=(ROOT/'scripts/package_garments93.py').read_text().replace('93','94').replace('92','93')
start=text.index("for key in ('passed'");end=text.index('base,payload=',start)
checks="""for key in ('passed','entire_physics_block_byte_exact93','all_bone_binds_preserved93','all_facial_morphs_preserved','only_buckle_and_folded_ends_source_edits','hero_source_byte_exact93','buckle_rim_and_placement_preserved','gold_material_byte_exact93','folded_ends_topology_uv_pair_thickness_preserved','no_added_simulation_work'):assert audit[key],key
assert audit['compiled_buckle_leather_intersections']==0 and audit['skeletal_pose_samples']==147
assert audit['old_triangles']==audit['new_triangles']==23222
assert visual['passed'] and visual['payload_hashes']==audit['payload_hashes']
for sample in visual['samples']:assert Path(sample['path']).is_file()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
"""
text=text[:start]+checks+text[end:]
start=text.index("readme='''");end=text.index("'''.replace",start)
readme="""YOUNG INVOKER FOR REM - BUILD 94: RESTORED DOMED BUCKLE AND TUCK
Restores the original Invoker buckle dome depth at the existing93 rim and
mounting position. Width, height, circular outline, material and waist paint
are retained. The natural reflective gold from92/93 is unchanged.
Shapes the thick folded/tucked leather into a smooth entry behind the buckle;
corresponding shell pairs move together, retaining the existing thickness.
The overlap follows the same waist transform as the buckle to stay aligned.
The shirt hems, smooth6mm waistband, cape and entire PHYS block remain93.
No new simulation, controls, guards, bones, materials, textures or triangles.
147 compiled animation poses show zero buckle/leather triangle crossings.
Protected surfaces/expressions,9 compiled views, resources, CRC and ZIP checked.
Native in-game playback still needs review; these renders do not run cloth.
Disable older builds, fully quit Deadlock, import this ZIP and relaunch.
Use young_invoker_rem_build94.vpk if asked. Disable/restart to uninstall.
No automatic installation or publication. Valve assets; book strap adapted
from Rem & Relaxation.
"""
text=text[:start]+"readme='''"+readme+text[end:]
(ROOT/'scripts/package_buckle94.py').write_text(text)
print('Prepared94 package checks')
