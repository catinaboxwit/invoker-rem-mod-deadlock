# Build 53 - rear yellow ribbons / cape shading (2026-11-14)

User asks for the rear yellow ribbons to remain above the cape and reports moving dark purple shapes on exposed cape surfaces. Base is Build52, including smaller book and camera-facing orbs. No native installation or publication is performed.

## Findings and changes

- The original Persona rear bow is a separate three-bone chain (`iv_cloth_dota_bow_rear_0..2`). Its extruded rings provided rotation but lacked collision against the later cape surface rig. The chain used very low attraction (0.16 authored -> 0.004096 native) and up to 85 mm stray travel. Roots remain pinned; attraction becomes0.30, intermediate/end stray28/45mm, point damping7/sec, collision radius0.30 Source units. Sleeve tuning is unchanged.
- Move only172 existing hanging-ribbon source positions up to12mm outwards in the actual standing reference frame, fading to zero at stitched roots. This builds on the original51 layer clearance. UVs, faces, skin weights and all bone binds/order/parents are unchanged.
- Add84 sphere-like capsule guards attached to existing cape surface controls. Their volumes lie under the surface; back faces provide approximately8mm nominal separation. Guards compile temporarily on layer0 then are remapped to native collision mask16 in PHYS. Exactly ten dynamic bow/ring controls gain bit16. All BVH internal masks are recomputed as child ORs. Every other cloth point excludes bit16, and every original collider retains its mask. Source2Viewer's local primary FeModel implementation reads native tree/rigid masks as32-bit integers; four authoring flags are an editor limitation. Native runtime still needs confirmation.
- Capsule parents are existing dynamic cape controls. Collision feedback between ribbon and cape is a proxy approximation, not full triangle self collision. Native transition/jitter checks are especially important.
- Existing cape fitting had left10 cape and9 shoulder triangles with vertex normals opposed to their current faces. Rebuild area-weighted normals using shared positions and authored normal-direction fans (18-degree cutoff), retaining original normal indices and hard edges. DMX has independent normal indices even for smooth corners: accumulating by index alone flattened the cape and was rejected in the first preview. Final version recovers smooth fans; seven cape and five shoulder narrow junction faces receive local corner corrections. All19 opposed results becomezero; texture maps, material/shader, front/lining colors and topology are retained. There are no exact duplicated cape triangles, and the material is already one-sided; coplanar double-sided rendering was not confirmed as the cause.
- Remove independently reconstructed rotation bases from all280 cape surface controls; position simulation, rods, mass, damping and movement bounds remain. This avoids per-point frame flips exposing lining and rotating normals independently. Source `transform_alignment=1`, empty node-base references withholds generated bases. `allow_rotation=false` alone does not lock dynamic frames; alignment0 still generated166 bases, so that intermediate experiment is discarded. Final compiled PHYS has ZERO cape surface bases and retains all27 original non-cape bases.
- Tradeoff: cape normals now follow their animated support frame as the point positions bend; this sacrifices some deep-bend normal response for stability. Do not claim exact Dota cloth shading or complete elimination of purple patches before native lighting confirmation. Genuine purple lining remains.

## Rebuild

1. `python scripts/author_cape53.py`
2. `python scripts/compile_cape53.py`
3. `python scripts/stage_cape53.py` (run on freshly compiled output, not already staged PHYS)
4. `python scripts/export_cape53.py` (opens its own log)
5. `python scripts/audit_cape53.py`
6. `tools/cli/Source2Viewer-CLI.exe -i staging/v53_compiled --recursive --stats --threads 4` -> reports/v53_full_parse.log
7. Blender background, existing clothes46 profile, `scripts/review_cape53.py` -> reports/v53_render.log. Check fresh visual JSON and logs, Blender may exit0 on Python exception.
8. `python scripts/package_cape53.py`

Numeric patching must preserve integer KV3 types for collision masks, including implicit constant0/1 values. `patch_kv5_numbers53.py` inserts true32-bit integer lanes for integer targets, unlike the older float-only patcher. Final stage checks every sphere/tree mask is an integer. An intermediate float-valued mask was caught by preview and discarded. Regenerate export/audit after each stage. Visual report payload hashes must match content audit before packaging.

Plan config/runtime_v53_plan.json; source addon invoker_rem_cape53; body models/invoker_rem/cape53/body_ribbons.dmx. Payload staging/v53_compiled. Helper remains45. Book52 source remains intact, including native pose-space translations; exact52 metadata is merged into compiled DATA after the source model compiles.

## Validation and limits

Source audit proves all positions outside selected ribbons are exact52. All UV/normal-index seams, triangles and weights remain. Native skeleton binds/order/parents and complete procedural metadata match52. All rods and inverse masses, original non-cape bases, non-ribbon integrators and hard physics are checked by control name (FE indices reorder). Only hero and regenerated body morph texture change;2288 resources are exact52. The morph texture MUST accompany the hero due to updated normal packing.

45 compiled pose samples check finite skins. Resource parsing/dependency checks, packed payload equality, VPK CRC, ZIP integrity and original DMM2.3.0 critical-path predicate are required by packaging. No critical ability/hero/generic tables are added.

Previews use actual compiled geometry, raster backface culling and an OFFLINE PBD approximation. `preview_ribbons53.py` evaluates local chain rods, goal travel and sphere guards after the cape approximation. It omits native solver scheduling and full game graph, body capsules for the local ribbon pass, live collision feedback and game lighting. Do not present them as in-game captures or proof of zero intersections. Check standing, running, turning and crouching in game, plus several light sources.

The broader Build51 cape-layer limitations and unconfirmed historical intro hang remain unresolved. This is a targeted test candidate. Rollback52; user-accepted belt base50 remains unchanged.

## Packaged result

Package audit passed. ZIP: `C:\dev\invoker-rem-mod\dist\mod-site\Young_Invoker_for_Rem_0.1.0_Build53.zip`. VPK SHA256: `e17d1ae5eaa35282eac56c29e11d2206c7cd597f85c3fad0709186358d8de14d`. All2290 resources parse,2288 match52, dependencies empty, original DMM critical predicate false/empty, CRC and ZIP pass. Final standing/side/run images inspected after smooth-fan correction; comparative image `assets/rigged/previews/v53_cape_ribbon_comparison.png`. Native game execution remains pending. No installation/publication.
