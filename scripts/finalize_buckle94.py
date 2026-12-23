"""Checkpoint the verified94 package without re-encoding historical notes."""
import json,hashlib,zipfile
from pathlib import Path
from runtime_common import ROOT
r=json.loads((ROOT/'reports/v94_package_audit.json').read_text());a=r['content_audit'];s=json.loads((ROOT/'reports/build94/authoring.json').read_text());assert r['passed'];path=Path(r['modsite_zip']);assert hashlib.sha256(path.read_bytes()).hexdigest()==r['modsite_zip_sha256']
for file,h in s['protected_archives'].items():assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==h
with zipfile.ZipFile(path) as z:assert z.testzip() is None
text=f'''BUILD 94 CHECKPOINT - 2026-11-16

User: retain93 outfit; return buckle dome; fold/tuck leather naturally behind
buckle without moving its placement. Base93, isolated SDK invoker_rem_buckle94.
Original Dota shoulder UV mapping restores55.477mm depth profile from the
original uniformly-scaled buckle. Undo only92's6mm depth normalization; keep
93 rim points,Y/Z,circular outline and weights. Dome grows from fixed rim.
Gold material and all textures unchanged93 (natural reflective, no emission).

Only source file belt_complete.dmx changes; only Gold_Buckle50 and
Hanging_Leather_Ends51 mesh states change. All hero/body/cape source bytes,
materials, waistband geometry/skin and other source meshes preserved93.
Thick leather outer/inner pairs translated together inX with a smooth mask
near buckle, maximum{s['folded_end_max_tuck_m']*1000:.3f}mm. Original shell thickness and Y/Z silhouette,
UVs and face topology retained.{len(s['folded_end_locked_vertices'])} overlap/adjacent vertices use the buckle's
common pelvis.4/spine0.6 paint, preserving contact under waist motion. Lower
tail retains{s['folded_end_original_fold_influence']:.3f} of the original93 fold influence; the rest follows
the common waist, avoiding the thigh lifting the tip into the buckle in dash.
Reference geometry preserved; source pose trials saved. No added solver work. Runtime count
23222 triangles/12material parts unchanged. Entire PHYS block BYTE EXACT93,
bone binds/names/parents and metadata preserved. Source intersections: old93
{s['source_intersections93']}, dome-only{s['source_intersections_dome_only']}, final94{s['source_intersections94']}.147 COMPILED skeletal samples zero buckle/leather crossings;
protected pose error{a['protected_surface_max_pose_error_m']:.9f}m. Facial morphs checked, max error
{a['decoded_morph_max_error']:.12g}.9 compiled front/side/top/run/crouch/melee/light views reviewed.
Native cloth/game playback NOT executed; in-game review remains necessary.

Only hero compiled resource differs;2307 resources exact93. No added assets.
2308resources parse, dependencies resolve,VPKCRC/readback,ZIPintegrity,DMM
critical-path and editor94 checks pass. Archives89-93 verified unchanged.
No game/profile writes, installation or publication performed.
Runtime {r['version']}
ZIP dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build94.zip
VPK SHA256 {r['vpk_sha256']}
ZIP SHA256 {r['modsite_zip_sha256']}

Tools: author_buckle94.py,compile_buckle94.py,stage_buckle94.py (always stage
after compiling to restore93PHYS/metadata),export_buckle94.py,audit_buckle94.py,
review_buckle94.py,package_buckle94.py,finalize_buckle94.py. Existing93 shirt
hem and6mm waistband checks/results carry over byte/attribute-identically.
README/RESUME legacy bytes preserved by ASCII prepend only.

'''
(ROOT/'reports/build94/CHANGES.md').write_text(text,encoding='ascii')
for name in ('README.md','RESUME.md'):
    file=ROOT/name;old=file.read_bytes()
    if not old.startswith(b'BUILD 94 CHECKPOINT'):file.write_bytes(text.encode('ascii')+old)
print('READY',path.name,round(path.stat().st_size/1048576,2),'MiB');print('ZIP SHA256',r['modsite_zip_sha256'])
