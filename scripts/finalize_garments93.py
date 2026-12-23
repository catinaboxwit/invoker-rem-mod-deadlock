"""Record the verified Build93 package; preserve legacy document bytes."""
import json,hashlib,zipfile
from pathlib import Path
from runtime_common import ROOT
r=json.loads((ROOT/'reports/v93_package_audit.json').read_text());a=r['content_audit'];s=json.loads((ROOT/'reports/build93/authoring.json').read_text());assert r['passed'];path=Path(r['modsite_zip']);assert hashlib.sha256(path.read_bytes()).hexdigest()==r['modsite_zip_sha256']
for file,h in s['protected_archives'].items():assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==h
with zipfile.ZipFile(path) as z:assert z.testzip() is None
text=f'''BUILD 93 CHECKPOINT - 2026-11-16

User asked to fix white/blue hems intersecting front-left and rear trousers;
make whole waist belt thicker, uniform/sturdy and in contact with blue shirt.
Explicit choice: "Fix geometry and animation-driven folds first; keep the
current solver unchanged". Do NOT add hem physics or modify the accepted cape
solver as part of this build. Base92; isolated SDK invoker_rem_garments93.
No game/profile writes, install or publication. Runtime {r['version']}.
ZIP dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build93.zip
VPK SHA256 {r['vpk_sha256']}
ZIP SHA256 {r['modsite_zip_sha256']}
Older89/90/91/92 archive hashes verified unchanged before/after packaging.

Body/source labels from unchanged46 indices:0blue shirt,1pants,4white rear
panel(12points/10tri),6/7white front panels(11points/9tri each). White panels
had independent leg-heavy paint, unlike the blue shirt. No original Dota body
cloth chains existed for these panels. Do NOT classify white hem as the
remaining invoker_kid_cape304tri: that primitive is upper-collar geometry.

Final white layer REBUILT as coupled under-hem: remove28 independent white
panel faces;32 blue boundary edges provide32 reverse-wound white lining
triangles sharing exact blue positions/paint, plus128 two-sided extension
triangles using32 added points. Visible white extension10mm. Original white
atlas region reused, no body texture/RGBA change. New edge points reference
clearance minimum {s['white_reference_vertex_clearance_min_m']*1000:.4f}mm from pants. Lining pairs have
zero deformation difference; extensions use corresponding blue edge weights.
This preserves a clean narrow white layer instead of the old pointed flaps.
Do NOT resurrect exploratory independent white-panel fitting/subdivision.

Blue lower-shirt geometry/paint fitted offline against actual posed trousers.
Uses existing pelvis/spine0/thigh bones,4 weights, body ref-mesh movement
bounded4cm during optimization. Signed triangle proximity uses winding sign,
not an infinite collision plane or full forward/radial swept envelope.
147 samples used; best sampled objective chosen, then standing shape receives
a final closest-surface correction. These fitting scores are NOT a proof of
zero clipping in every native animation; no native graph/cloth solver ran.
Fray cards retain original92 relative layout, transported with nearby blue
triangles and matching paint. Snapping every root directly onto the boundary
made duplicate-looking hem rows and was rejected. Alpha cutout remains91.

Band: closed6mm beveled section,64segments, original6.2316cm width. Smooth
second-harmonic oval profile, common pelvis.4/spine0.6 paint: one affine waist
transform, no per-vertex leg paint reproducing shirt dents/ripples. Original
leather color retained, flat tangent normal and rough166/255 replace the body
wrinkle normal. Hidden painted waist/border tucked0.5mm inside band's inner
surface and1.5mm within its height, with common waist paint (110points).
Select BOTH UV island and lower-body spatial region: collar trim shares V
coordinates. Scope audit caught upper trim selected by V alone; restored it
exact92 before packaging. No upper torso/neck/head edit is shipped.

Shallow round gold material/6mm profile retains92, re-seated to new belt.
Original thick folded leather keeps topology/UV/closed shell and Z/Y outline;
smooth forward seating field (max{s['folded_belt_shirt_seating_max_m']*1000:.3f}mm) clears reshaped shirt.
Lower paint follows local shirt; upper fold follows stable waistband.

Entire PHYS block BYTE EXACT92, all bone binds/names/parents and metadata
unchanged. No extra controls/guards/bones/constraints. All cape source arrays,
long paired lining, short strands, capelet, rear ribbon, front bow, sleeves,
hair, hands/pants and face geometry protected.147 posed checks protected
surface error {a['protected_surface_max_pose_error_m']:.9f}m; white lining pair error
{a['white_lining_pair_max_pose_error_m']:.9f}m.336 morph attributes checked, max decoded error
{a['decoded_morph_max_error']:.12g}. Keep original face-corner identities and normal/UV
prefixes when adding body faces. Compacting/reindexing untouched corners can
inflate head morph aliases (7322 vs1907); preserving originals restores1907.
Never use replace_mesh on Invoker_Body: it discards facial deltaStates.

Render triangles23090 ->23222 (+132,~0.57%);12 material parts remain. Body
used render vertices3355 ->3801; head1907 unchanged. Runtime rendering cost
is not zero; FPS/GPU timing unmeasured. No added cloth solver work/settings.
2308 resources parse/deps resolve;2304 old resources exact92,3changed(hero,
morph atlas and leather material),1 new combined leather normal/rough texture.
VPKCRC/readback,ZIP bytes,DMM checks and editor93(6156checks/3poses0error) pass.
23 current compiled renders include front/back/side/run/crouch and lighting.
Skeletal renders do not execute native physics. User still needs game motion
review; this is the chosen geometry/animation pass, not new collision response.

Rebuild: author_garments93.py (calls layer_hem93,finish_contact93,seat_belt93,
preserve_corners93),compile_garments93.py,stage_garments93.py,
export_garments93.py,audit_garments93.py,node preview/test_cape_editor.mjs 93,
Blender review_garments93.py,Source2Viewer full parse,package_garments93.py,
finalize_garments93.py. Always stage after compiler to restore92PHYS/metadata.
README/RESUME contain legacy bytes: prepend ASCII, never re-encode whole file.

'''
(ROOT/'reports/build93/CHANGES.md').write_text(text,encoding='ascii')
for name in ('README.md','RESUME.md'):
    file=ROOT/name;old=file.read_bytes()
    if not old.startswith(b'BUILD 93 CHECKPOINT'):file.write_bytes(text.encode('ascii')+old)
print('READY',path.name,round(path.stat().st_size/1048576,2),'MiB');print('ZIP SHA256',r['modsite_zip_sha256'])
