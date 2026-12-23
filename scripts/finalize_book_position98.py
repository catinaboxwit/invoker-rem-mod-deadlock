import json,hashlib,zipfile
from pathlib import Path
from runtime_common import ROOT
r=json.loads((ROOT/'reports/v98_package_audit.json').read_text());assert r['passed'];a=r['content_audit'];path=Path(r['modsite_zip']);assert hashlib.sha256(path.read_bytes()).hexdigest()==r['modsite_zip_sha256'];author=json.loads((ROOT/'reports/build98/authoring.json').read_text());reading=json.loads((ROOT/'reports/build98/reading_clearance.json').read_text());idle=[s for s in reading['samples'] if s['clip']=='out_of_combat_stand_idle'];assert len(idle)==8 and max(s['book_cape_triangle_intersections'] for s in idle)==0
for file,h in author['protected_archives'].items():assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==h
with zipfile.ZipFile(path) as z:assert z.testzip() is None
text=f'''BUILD 98 CHECKPOINT - 2026-11-16

User rejected97's15deg book tilt; requested capelet clearance while keeping
the tome's rotation close to original.98 restores ALL96 book rotation and
scale fields EXACTLY, then changes only reading translation targets. Zero
added rotation, no resize. All97 cleanup/belt/buckle/neck/orb changes retained.

Position-only search used96 orientation. Chosen overall-book-plane slide
with2percent clearance margin: local pillow1 delta metres
{a['reading_slide_local_m']}; magnitude{a['reading_slide_distance_m']*100:.3f}cm.
Reference Blender world delta metres{a['reference_world_slide_blender_m']}.
Approx5.8cm outward,7.6cm forward,5.9cm up in the reference pose. Sliding
within the overall page plane avoids a large normal-direction hand gap;
it does not constitute a native finger-contact solver. Hand/arm animation
itself is unchanged. Native grip appearance still needs user review.

Translations ramp only during the existing book-opening clock40->48; closed
carry exact.337 dense clock samples: closed error{a['book_closed_max_error_m']:.12g}m,
translation target error{a['book_translation_target_max_error_m']*1000:.6f}mm; quaternion/scale fields
and evaluated rotations exactly96. Reading pose clearance:8 sampled settled
poses zero book/cape crossings. Opening transition can still intersect;
see reading_clearance.json. Native animated cloth was NOT simulated.

Only hero DATA metadata differs from97; every other model block (including
all mesh/morph/skin/physics data), all other resources/materials/textures,
graph/clip/audio and capelet source geometry are preserved. No added bones,
guards or solver work.2305resources parse, dependencies resolve,VPKCRC and
byte readback,ZIPintegrity,DMM checks pass.96/97 archives unchanged.
No install/publication/profile writes. SDK invoker_rem_bookposition98.
ZIP {path.name}
ZIP SHA256 {r['modsite_zip_sha256']}
VPK SHA256 {r['vpk_sha256']}

Rebuild: build_book_position98.py,prepare_book_position98_tools.py,
export_book_position98.py,audit_book_position98.py,Blender
review_book_position98_clearance.py,full resource parse,package_book_position98.py,
finalize_book_position98.py. Search output position_final_probe.json retained.
README/RESUME legacy bytes preserved with ASCII prepend.

'''
(ROOT/'reports/build98/CHANGES.md').write_text(text,encoding='ascii')
for name in ('README.md','RESUME.md'):
    file=ROOT/name;before=file.read_bytes()
    if not before.startswith(b'BUILD 98 CHECKPOINT'):file.write_bytes(text.encode('ascii')+before)
print('READY',path.name,round(path.stat().st_size/1048576,2),'MiB')
