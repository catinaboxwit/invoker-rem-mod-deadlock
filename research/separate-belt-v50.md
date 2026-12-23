# Separate belt - Build 50, 2026-11-13

User rejected the previous belt correction: it enlarged the blue lower shirt rather than making the brown belt sit over it. Build 49 is not an accepted belt fix.

## Current source and package

- Plan: `config/runtime_v50_plan.json`; payload `staging/v50_compiled`.
- Hero source addon: `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_belt50`.
- Hero mesh: `models/invoker_rem/belt50/body_restored_shirt.dmx`.
- Independent accessory: `models/invoker_rem/belt50/separate_belt.dmx`.
- Package: `dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build50.zip`.
- Helper graph source remains Build 45. No profile installation or publication.

## Actual belt change

Restores Build 46 tunic and shoulder source positions/skin, undoing the enlarged blue waist section. Authors a new constant-width brown leather loop from the actual standing shirt envelope, using the Persona body atlas. The 45 mm wide band has 2 mm thickness and closed edges, 512 triangles. The original gold buckle (198 triangles) is removed from the main shoulder mesh and added to the accessory. It is fitted outside the shirt and seated at the band's upper edge.

Both use a pelvis/spine_0 waist skin field. Local shirt support vertices, including the lower shirt folds that could rise through the accessory during backward running/casting, use matching anchors with a soft lower transition. They are inverse-bound to preserve the actual standing shirt shape. This is not a dynamic collision simulation for the belt; compatible geometry and skinning prevent the sampled intersections. Compiled maximum standing shirt deviation is 0.671 mm from Build 46. Pants, sleeves, head and other accessories are not enlarged.

The accessory is a third embedded RenderMeshFile. Bone count/order/binds remain exactly Build 49 (791). No new animation channels. The compiler must also regenerate and stage the body morph texture because vertex packing changes; leaving the old texture risks face/morph corruption.

## Checks and evidence

- `reports/v50_content_audit.json`: protected skeleton, metadata, exact Build 49 PHYS bytes, 63 animation pose checks, head and protected accessory checks pass.
- `reports/v50_belt_contacts.json`: precise triangle checks of belt and buckle against the shirt, 8 clips x 3 times = 24 samples. Zero crossing triangles in these samples. This does not prove every game pose is clear.
- `reports/v50_full_parse.log`: all 2,290 resources parsed.
- Only hero model and generated body morph texture differ from Build 49; other 2,288 resources match.
- `reports/v50_package_audit.json`: dependency closure, packed bytes/CRC, ZIP integrity and original DMM 2.3.0 critical-path predicate.
- Previews: `assets/rigged/previews/v50_after_belt_{front,side,back,crouch,only}.png`.
- Same raster culling and lighting before/after. Cape settling is an offline PBD approximation, not Valve's native solver. Belt checks use actual compiled animation skinning without this solver.

## Rebuild

Run, in order, from the project root:

1. `python scripts/author_separate_belt50.py`
2. `python scripts/compile_separate_belt50.py`
3. `python scripts/stage_separate_belt50.py`
4. `python scripts/export_separate_belt50.py` (it opens its own export log; do not redirect stdout to that same log)
5. `python scripts/audit_separate_belt50.py`
6. Blender background: `scripts/measure_belt50.py`
7. Source2Viewer CLI: `-i staging/v50_compiled --recursive --stats --threads 4`, save full parse log.
8. Blender background: `scripts/review_separate_belt50.py` (or `-- --after-only` with existing before evidence).
9. `python scripts/package_separate_belt50.py`

Use the existing clothes46 Blender profile and extension site path; see earlier build scripts. Blender exit status alone is insufficient: inspect logs for Python tracebacks and ensure reports/images are current.

## Retained Build 49 cape work / limits

Build 49 replaced sparse long-outer-cape skinning with 280 surface controls (48 fixed, 232 dynamic), native distance rods, neutral root-oriented frame, and isolated torso/hip/thigh guards. Exact 49 PHYS bytes and procedural metadata are retained in 50. Sleeve damping remains 7/sec with Build 48 reduced movement limits. The cape offline approximation still finds contact in some cast/crouch poses; native clipping reduction is unverified. Do not claim all garment clipping is solved.

Build 49 failed prototypes (proxy-only cloth, pointwise rest projection, extreme root-angle probes) are not used. The cape source rest geometry is preserved. New surface bones use the actual mesh DAG's 90-degree Z transform, and source bind transforms are matched by name, not by list zip.

## Next in-game validation

Enable only Build 50, restart, inspect brown belt and gold buckle while standing, backward running, crouching and casting; check lower shirt bending, reading idle/book opening, cape and sleeves. Current work does not establish a fix for the unconfirmed third-party intro freeze. No native game or manager import performed during this revision.
