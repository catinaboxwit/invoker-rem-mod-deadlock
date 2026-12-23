"""Record the packaged repair and preserve legacy README/RESUME byte encoding."""
import json,hashlib,zipfile
from pathlib import Path
from runtime_common import ROOT
r=json.loads((ROOT/'reports/v92_package_audit.json').read_text());a=r['content_audit'];author=json.loads((ROOT/'reports/build92/authoring.json').read_text());assert r['passed'];file=Path(r['modsite_zip']);assert hashlib.sha256(file.read_bytes()).hexdigest()==r['modsite_zip_sha256']
for path,h in author['protected_archives'].items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h
with zipfile.ZipFile(file) as z:assert z.testzip() is None
text=f'''BUILD 92 CHECKPOINT - 2026-11-16

Implemented approved cape lining + shallow flush gold buckle plan. User says
purple patches morph even idle; chose shallow flush plate, not raised dome.
Isolated SDK addon invoker_rem_repairs92, BASE91, no install/publication or
live game/profile writes. Runtime {r['version']}.
ZIP dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build92.zip
VPK SHA256 {r['vpk_sha256']}
ZIP SHA256 {r['modsite_zip_sha256']}
ZIP89/90/91 protected archive hashes verified before/after packaging.

Cause evidence: original matching Dota long topology and Build77 had0 proper
nonadjacent triangle piercings. Later79 independent depth fit introduces them;
current91 has112 true interior piercings, centered around57-79cm height.
Not merely loose UV seam weights:168 coincident long vertex pairs have exact
matching skin rows. Purple lining was deformed independently of the grey/gold
outer triangles. Static/FE movement can expose those intersecting surfaces.
Native force/trajectory was not captured; don't claim native solver diagnosis.

92 preserves ALL long outer positions/skin/normals/UVs. Removes208 old lining
triangles; duplicates344 outer triangles with exact same source position
indices/skin and reverse winding/normal. Original lining UVs transferred from
Dota lining triangles by closest projection separately for left/right.
Keeps actual purple backing on inward views. Long552 ->688tri; compiled344
triangle pairs/1032 paired vertex corners have EXACT equal bind positions and
named skin rows, opposite winding. Same linear blend deformation for any
bone transforms; no independently moving lining triangles. Rest proper
piercings112 ->0. The whole cloth can still fold under native physics; this
does not prove absence of all scene collisions or all legitimate lining views.

Buckle old5.5477cm deep, minimum22.22mm off band/rear23-33mm. New shallow6mm
profile follows local band front with1mm nominal seat; existing band bone
paint sampled at corresponding contact, not rigid pelvis-only. Round13.5025cm
reference outline, original closed topology and engraved normal map retained.
Compiled sampled rear overlap clearance {a['min_buckle_rear_contact_mm']:.4f}..{a['max_buckle_rear_contact_mm']:.4f}mm over147poses.
Normal-map engraving retained; source RGB uniform(230,195,95), real metal255,
rough89/255~.35, AOwhite, F_SELF_ILLUM0, black rim/selfillum masks. Original
painted orange highlights removed. PBR scene/NPR lighting remains active;
gold still tints reflected light. Neutral/cool/warm renders inspected.

Entire PHYS block BYTE EXACT91, all skeleton binds/order and proxy/VMDL source
unchanged. No new guards, simulated bones, controls or constraints. Stage
must restore91PHYS+metadata after every compile. Main shirt/bow/capelet/button,
short strands, belt band/ends, head/hair/sleeves/book source and pose geometry
protected; compiled protected surface error {a['protected_surface_max_pose_error_m']:.9f}m over147poses,
paired surface error {a['paired_surface_max_pose_error_m']:.9f}m. Facial morphs decoded max error
{a['decoded_morph_max_error']}. No new body depression or cape layout/length changes.

Render model triangles22954 ->23090 (+136~0.59%),12 material draw parts remain.
Cape render buffer2276 ->2498 vertices. No native FPS/GPU timing measured.
2307resources parse/deps resolve,2302 existing resources exact91; only hero
and existing gold material changed,3 new mask/color textures. VPKCRC/readback,
ZIP integrity and DMM paths pass.23 NEW compiled skeletal previews, no native
cloth solver. Editor92 6156checks/3poses0error, editor91 regression4824checks
0error. Test adapts expected long selection688 for92; short472 and remaining
cape2022 preserved. Editor browser UI not separately exercised.

Rebuild: author_repairs92.py,compile_repairs92.py,stage_repairs92.py,
export_repairs92.py,audit_repairs92.py,node preview/test_cape_editor.mjs 92,
Blender review_repairs92.py,Source2Viewer full parse,package_repairs92.py,
finalize_repairs92.py. Source/script names are isolated; do not rerun91 author
over92. Preserve older build archives. Native idle appearance, moving cloth
and in-game lighting remain for user validation. No automatic installation.
README/RESUME are legacy encoding; this checkpoint prepends ASCII bytes only.

'''
(ROOT/'reports/build92/CHANGES.md').write_text(text,encoding='ascii')
for name in ('README.md','RESUME.md'):
    path=ROOT/name;previous=path.read_bytes()
    if not previous.startswith(b'BUILD 92 CHECKPOINT'):path.write_bytes(text.encode('ascii')+previous)
print('READY',file.name,round(file.stat().st_size/1048576,2),'MiB; all archive checks pass')
print('ZIP SHA256',r['modsite_zip_sha256'])
