"""Record the release audit and checked candidate; no game/profile writes."""
import json,hashlib,zipfile
from pathlib import Path
from runtime_common import ROOT
r=json.loads((ROOT/'reports/v97_package_audit.json').read_text());assert r['passed'];a=r['content_audit'];path=Path(r['modsite_zip']);assert hashlib.sha256(path.read_bytes()).hexdigest()==r['modsite_zip_sha256'];old=json.loads((ROOT/'reports/v96_package_audit.json').read_text());original=json.loads((ROOT/'reports/release96/audit.json').read_text());reading=json.loads((ROOT/'reports/build97/reading_clearance.json').read_text());author=json.loads((ROOT/'reports/build97/authoring.json').read_text())
for name,h in author['protected_archives'].items():assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h
with zipfile.ZipFile(path) as z:assert z.testzip() is None
oldzip=Path(old['modsite_zip']).stat().st_size;newzip=path.stat().st_size;payload_bytes=sum(x['bytes'] for x in r['resources']);oldbytes=sum(x['bytes'] for x in old['resources']);idle=[x for x in reading['samples'] if x['clip']=='out_of_combat_stand_idle'];assert len(idle)==8 and all(x['book_cape_triangle_intersections']==0 for x in idle)
report=f'''# Release review: Build 96 audit and Build 97 candidate

Date: 2026-11-16. Compared with the installed Deadlock build 26546669. This is an offline asset audit, not a native game benchmark or a guarantee against crashes in every game state. No installation, game/profile modification or publication was performed.

**Verdict:** binary/package/dependency/animation validation passes. Build 97 is a reasonable release candidate for an in-game smoke test. I would not describe it as a fully polished, performance-certified public release yet: opening-transition clipping, shirt-hem appearance, and native cloth/FX frame time still need review.

## What was checked

- Build 96: all 2,313 compiled resources parsed; exact ZIP/VPK bytes, per-entry CRC/readback and file hashes verified. No missing direct dependencies or dependency cycles against the installed game archives.
- All 13 model resources, 115 particle systems, 18 materials and 128 textures inspected. No non-finite rendered positions/weights, invalid weight sums or zero-area triangles found in the hero's 12 render parts.
- 35 reachable animation graphs, 3,496 graph nodes and 55 custom graph/clip pairings checked: zero graph/skeleton or custom clip/skeleton mismatches. The older helper skeleton warnings in historical logs are not present in the current graph structure.
- Current stock hero graph bindings, camera/gameplay/sound metadata remain compatible. All native metadata keys outside the deliberately modified bone constraints compare equal.
- Build 97: {len(r['resources'])} resources parse, dependencies resolve, VPK CRC/readback and both ZIPs pass. Only compiled resource files plus README are shipped; no executables/config/global hero or ability tables. The cached DMM 2.3.0 critical-path check passes; this is not a claim about every future manager/game version.

## Safe cleanup implemented in Build 97

1. Two book-strap normal/roughness textures reduced from 2048x2048 to 1024x1024. Normal vectors are averaged and renormalized. Their mip payload falls from 10.67 MiB to 2.67 MiB: **8 MiB saved when those textures are loaded**. Book page/color textures, text, geometry, skin and scalar material parameters are preserved. Some very fine strap normal detail is intentionally reduced.
2. Removed {len(a['removed_resources'])} private, unreferenced/superseded textures, including old colors, an unused book morph atlas and the old large normals. Every remaining resource reference was checked against the removed set. Removing an already unused texture reduces package size, not active GPU work.
3. Raw resource payload: {oldbytes/1048576:.2f} -> {payload_bytes/1048576:.2f} MiB. Mod-manager ZIP: {oldzip/1048576:.2f} -> {newzip/1048576:.2f} MiB.
4. User's latest belt change: compiled main color is exactly **#260602**, with lighter top/bottom piping. The band shape, sturdy thickness and gold buckle placement/finish remain intact.
5. Reading-only book adjustment: 15-degree tilt around its grip/root pivot. Capelet mesh, skin, PHYS, head/neck settings, camera-orb correction and closed carrying pose remain unchanged. Dense RBF checks: closed surface error {a['book_closed_surface_max_error_m']:.3g} m; maximum error from the intended rigid tilt {a['book_rigid_target_max_error_m']*1000:.3f} mm. All 8 sampled settled-reading poses show zero book/cape triangle crossings. Opening frame 30 still shows crossings; this transition has not been fully repaired.

The four changed existing resources are the hero's book constraint metadata, waistband material and two book materials. Three small texture resources are added. All model mesh/skin/morph buffers and the entire cloth PHYS block are byte-identical to Build 96. Existing 95/96 archives are preserved.

## Performance findings

| Area | Observed cost | Assessment |
|---|---|---|
| Render geometry | 23,222 triangles; 12 material draws | Not the obvious bottleneck. Stock Rem has substantially more authored geometry: summing its possible mesh pieces gives 200,071 triangles/19 draws at LOD0 and 24,692/13 at its lowest LOD. Body-group visibility can reduce those stock totals; these are asset counts, not live GPU timings. |
| LODs | No authored distance LOD reduction in this mod; stock has four levels | Worth considering later, but the mod's whole mesh is already below stock's aggregate lowest-LOD triangle count. Do not destabilize the cape just to add an untested decimator. |
| Rig/animation | 801 skeleton entries vs stock 283; only 186 named bones actually influence rendered vertices | More CPU bookkeeping than a simple mesh swap. The book has a 67-sample driver for 95 controls; total model constraints159. Many entries are compatibility/driver/cloth controls, so deleting every unskinned bone would break the rig. |
| Cloth | 109 dynamic nodes vs stock97; 338 rods vs stock590 | Dynamic node count itself is not extreme. |
| Cloth collision | 149 capsules +126 boxes vs stock5 capsules; four extra solver iterations vs stock0 | Main CPU profiling concern. Collision masks/tree broad phase matter, so collider counts cannot be converted into an FPS multiplier. Preserved the working solver instead of removing guards blindly. |
| Orbs/FX | Three animated reading models, control-point guide systems, persistent deferred lights and translucent effects | Likely GPU/CPU profiling target, especially idle reading on lower-end hardware. The 115 files are not 115 simultaneously active effects. No measured frame-time claim is made. |
| Textures | Build96 sum of declared mip buffer payloads about37.25MiB; two strap normals alone10.67MiB | Specific book-map saving is verified. Total payload bytes are not process VRAM; streaming, formats and residency change the real allocation. |
| Duplicate FX textures | About6.08MiB of byte-identical copies at different names in96 | Potential later alias/dedup optimization. They remain because blindly deleting referenced texture aliases can break effects; no claim all copies are resident together. |
| Voices | 1,982 sound resources; about52.74MiB on disk | File count/package size is not a measure of simultaneous playback or frame work. Kept the requested Persona voice coverage. |

Static shirt depressions and solid belt thickness are ordinary skinned geometry. They do not run a continuous mesh-depression solver. The current body/cape guards are primitive collision data, not dense rendered collision meshes. The extra collision work is principally a CPU/solver question rather than automatically heavy GPU geometry work.

## Remaining issues and public-release gates

- **Opening transition:** the settled reading pose is improved, but the sampled opening frame30 still has book/cape crossings. Do not advertise universal no-clipping. Review opening/closing from rear and side cameras in Deadlock, because native cloth motion is absent from these offline renders.
- **Shirt/fray appearance:** exported run/crouch/front views still show detached-looking ragged strips and white edges near the trouser tops. Some is original cutout-card construction, but the current appearance deserves a native render check before calling the outfit fully polished. No unsolicited capelet/shirt mesh reconstruction was performed in this cleanup.
- **Native performance:** no CPU/GPU frame-time or FPS benchmark was run. Compare Build97 enabled/disabled in the same warmed-up scene, settings and camera: ordinary idle, reading idle, running/jumping/crouching, sustained firing, helper/ability effects, and several soul pickups. Watch CPU/GPU milliseconds and spikes, not just an FPS average. A light-FX/cloth preset should be based on those measurements, not guessed changes to the working guards.
- **Compatibility disclosure:** the shared soul-container model and 8 generic soul-particle overrides also change visuals while playing other heroes and may conflict with other soul mods. Keep this in the public description. Other Rem replacements will overlap many paths. Subtitles/hero naming remain Rem despite Persona voice.
- **In-game smoke test:** verify the #260602 belt borders and champagne gold under neutral/warm/cool lighting; reading orb camera tracking through a half-turn; book opening/closing; cape settling and ground contact; facial expressions; spawn/death/respawn; helper and soul pickup visuals. Use one Invoker build at a time and restart fully.

## Files and reproducibility

- Candidate: `{path.name}`; SHA256 `{r['modsite_zip_sha256']}`.
- Machine-readable initial audit: `reports/release96/audit.json` and `stock_lods.json`.
- Candidate verification: `reports/v97_content_audit.json`, `v97_package_audit.json`, `build97/reading_clearance.json`, `v97_full_parse.log`.
- Rebuild: `build_release97.py`, `patch_book_clearance97.py`, `export_release97.py`, `audit_release97.py`, Blender `review_release97_clearance.py`, full resource parse, `package_release97.py`, `finalize_release97.py`. Reapply the book patch after rebuilding the base cleanup because the builder starts from96.
'''
(ROOT/'reports/build97/RELEASE_REVIEW.md').write_text(report,encoding='utf8')
text=f'''BUILD 97 CHECKPOINT - 2026-11-16

Full96 offline release audit, safe book normal reduction/orphan cleanup, then
user steering: belt#260602 with lighter top/bottom borders; small reading
book/capelet clearance adjustment preserving capelet mesh. Main compiled
color38/6/2; border132/94/70. Book tilt15deg around grip, reading-only, no
closed-carry change.8 settled-reading samples zero book/cape intersections;
opening frame30 still intersects. No native cloth/particle/game execution.
All geometry/skin/morph data and PHYS exact96; no risky solver/bone pruning.
2 book normals2048->1024,8MiB mip payload saved;11 old/superseded textures
removed after reference checks.23,222triangles/12parts; 801rig entries,
186actually skinned bones; cloth109dynamic nodes,149capsules126boxes,+4iters.
Full review reports/build97/RELEASE_REVIEW.md. Treat as release candidate
pending native frame-time, opening transition and shirt/fray visual review.
Public README now discloses shared soul visuals and preserved Rem subtitles.
No install/publication/profile writes.95/96archives preserved.
ZIP {path.name}
ZIP SHA256 {r['modsite_zip_sha256']}
VPK SHA256 {r['vpk_sha256']}

'''
(ROOT/'reports/build97/CHANGES.md').write_text(text,encoding='ascii')
for name in ('README.md','RESUME.md'):
    file=ROOT/name;before=file.read_bytes()
    if not before.startswith(b'BUILD 97 CHECKPOINT'):file.write_bytes(text.encode('ascii')+before)
print('READY',path.name,'ZIP MiB',round(newzip/1048576,2),'old',round(oldzip/1048576,2));print('REVIEW reports/build97/RELEASE_REVIEW.md')
