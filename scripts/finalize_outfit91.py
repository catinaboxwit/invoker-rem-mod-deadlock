"""Record the final Build91 checkpoint without re-encoding legacy documents."""
import json
from runtime_common import ROOT
r=json.loads((ROOT/'reports/v91_package_audit.json').read_text());a=r['content_audit'];b=json.loads((ROOT/'reports/build91/belt_authoring.json').read_text());c=r['belt_contact_audit'];assert r['passed']
text=f'''BUILD 91 CHECKPOINT - 2026-11-16

Implemented approved belt/bow/hem plan from immutable Build90, isolated SDK
addon invoker_rem_outfit91. No install/publication or live game/profile edits.
Runtime version {r['version']}.
ZIP dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build91.zip
VPK SHA256 {r['vpk_sha256']}
ZIP SHA256 {r['modsite_zip_sha256']}
Build89 and Build90 ZIP hashes verified unchanged before/after packaging.

OG buckle/end geometry recovered from original Dota shoulder UV/corner data,
uniform .44 reference scale. Buckle restored circular 13.5025cm W/H instead
of stretched 17cm tall; uses rigid EXISTING pelvis bone. Dedicated PBR gold,
real white metal/AO mask and ~.35 roughness, original color/normal, no glow.
Explicit PNG masks are necessary: earlier constant metal/AO inputs exported
near1/255; final compiled ORM checked AO255, metal254-255, rough82-99.
Original end width11.2945cm and length25.6324cm preserved, including tips below
shirt. Closed3mm shells; split pinched original trim triangle fans before
extrusion. Closed beveled4mm waistband, 64segments, OG6.2316cm band width.
Weights follow local shirt/pants/band contact using existing bones; offline
contact-plane fitting, no new runtime constraint/guard/particle. Avoid global
forward/radial swept envelopes: moving folds drove gross floating distortions.
Final band max additional fit2.672cm, ends4.410cm; buckle1.580cm seat adjustment.

Whole FRONT knot/loops/tails scaled1.4 beneath fixed button (202 sourcepoints),
front proxy8 and two existing tie rest translations scale together. Stage
exact90 binary PHYS, patch ONLY 17 front-tie spatial controls/offsets/rod
lengths/radii/fit data. Rear cape render geometry and all masses/integrators,
collision masks, 126boxes+149capsules and non-front spatial data exact90.
149controls/86dynamic points/338scalar rods remain. Front geometry can alter
existing contacts; no FPS/GPU timing claim without native profiling.

Main shirt opacity was lost: current RGB retained, original RGBA alpha copied
losslessly, F_ALPHA_TEST1 cutoff.5.64 original hem cards/256source paint points
follow local shirt root paint, idle shape retained (<{a['hem_reference_max_error_m']*1000:.3f}mm
compiled difference). Original fray texture/UVs remain. No new body depression.
Main body except cards, rear layers, button, sleeves, head/hair/book and all
facial source/decoded morphs protected; max sampled posed surface difference
{a['protected_surface_max_pose_error_m']*1000000:.3f} micrometers.147 skeletal poses tested.
441 belt mesh/pose checks compare compiled vertices to their authored contact
triangles; minimum covered clearance {c['minimum_sampled_contact_plane_clearance_mm']:.4f}mm.
Infinite contact planes outside their triangle footprints are NOT collisions;
raw unbounded minima remain in report. This is not all-triangle, all-animation
or native solver proof.18 skeletal previews, including moving/closeup views;
native lighting, cloth and any other shirt/limb overlap still need game review.

Triangles {a['old_triangles']} -> {a['new_triangles']} (+{a['triangle_increase']},
{a['triangle_increase']/a['old_triangles']*100:.2f}% of this render model); material draw parts
{a['old_material_draw_parts']} -> {a['new_material_draw_parts']}. No new simulated bones/guards.
Alpha test and extra material/geometry have rendering costs; FPS unmeasured.
{r['compiled_resources']} resources parse, all dependencies resolve to package/stock game,
{r['unchanged_build90_resources']} old resources exact90,2changed and9added. Unreachable
compiler/cache textures excluded from payload. VPK CRC/readback, ZIP bytes,
DMM critical-path checks and cape editor (4824 checks) pass.

Rebuild order: author_cloth91.py (resets belt to90!), author_belt91.py,
compile_outfit91.py, stage_outfit91.py, export_outfit91.py,
audit_outfit91.py, audit_belt_contact91.py, node preview/test_cape_editor.mjs 91,
Blender review_outfit91.py, Source2Viewer full parse,
package_outfit91.py, finalize_outfit91.py. Always stage after compiler; compiler
defaults do not contain the accepted rear-cape tuning. Do not rerun old build
packagers, overwrite older ZIPs or stack exploratory cape changes.
README/RESUME have legacy bytes: prepend ASCII, never re-encode entire files.

'''
(ROOT/'reports/build91/CHANGES.md').write_text(text,encoding='ascii')
for name in ('README.md','RESUME.md'):
    path=ROOT/name;old=path.read_bytes()
    if not old.startswith(b'BUILD 91 CHECKPOINT'):path.write_bytes(text.encode('ascii')+old)
print('RECORDED Build91 checkpoint')
