# Build 46 — fitted clothing deformation, 2026-11-13

The user identifies lower torso/shirt, the sleeve-to-shoulder shirt connection, clothing around the waist and trousers above the boots as the main problem areas. Build 45 is the cumulative baseline; its helper graph correction is retained. The accepted hero authoring source is Build 44.

## Original Dota comparison

Inspected the original Persona body/parts meshes, UVs, skin influences, animation reference and compiled FeModel (`assets/invoker_persona/physics_reference/persona.vmdl_c`). Dota's model has 229 physics controls and the current port has 182. Dota's cloth includes sleeves, cape, collar, bow and tie, with proxy fitting/soft offsets. The spine entries in that physics model are static anchors; there are no thigh/deltoid/leg dynamic cloth controls for the fitted shirt and trousers. Those areas principally deform with skeletal skinning. Dota also has shoulder/thigh support bones (`deltoid_0_*`, `thigh_0_*`) with real skin influences; the initial port merged those influences into the main limb bones. Build 46 does not claim to restore those separate Dota joints or their animation.

The original body has no nonzero exported garment morph targets. Separate sleeves have forearm-out and cosmetic loadout morph targets, but these are not lower-torso/trouser corrective shapes. Adding loose cloth simulation to fitted trousers would not reproduce their original setup. The original Dota animations also exhibit some skeletal surface strain in offline FK; zero stretching is not a reasonable promise.

Valve's installed ModelDoc help describes structural/bend/shear springs, animation goals, suspenders and translation locking. It also explicitly distinguishes Dota's heightmap ground collision from Citadel's lack of that ground implementation. Existing native cape/cuff physics was therefore preserved instead of copying the complete Dota solver data/settings onto a different fitted rig. Primary help mirror: [Valve ModelDoc tool help](https://github.com/SteamTracking/GameTracking-CS2/blob/master/game/core/pak01_dir/resource/toolhelp_modeldoc_editor_english.txt). Viewer limits: [Source 2 Viewer export fidelity](https://s2v.app/ValveResourceFormat/guides/format-support).

## Change

Local, seam-aware smoothing of anatomical skin-weight transitions on the body/shirt, shoulder piece and upper sleeve connection. Neighborhoods join coincident rest-position seams for painting; actual geometry/UV vertices remain separate. Influences remain nonnegative, normalized and limited to four per vertex. Vertices with cloth, hand, finger, ankle, head or neck influences are protected. No new runtime bones, simulation controls, gameplay data or animation clips are added.

Six initial paint strengths were compared. The chosen three-step trial is bounded over 189 sampled compiled FK poses: approximately 2.5 cm maximum surface difference on the body, 1.8 cm on other corrected pieces before native weight quantization. A further waist guard backs off paint near edges where it aggravates already severe strain. The compiler's four-weight quantization leads to slightly different final bounds; the final compiled audit measures those differences and retains a 3 cm body / 2.2 cm other-piece verification limit.

Only the hero model changes. All other **2,289 Build 45 resources are byte-identical**. On the hero:

- Rest positions remain within 0.5 micrometre of the previous export; actual source positions are unchanged. Triangle indices, UVs and inverse binds match exactly.
- All texture/material resources are byte-identical; this is not a texture repaint, new atlas or texture scaling effect.
- Compiled changed vertices: body 1,655; cape-material shoulder/torso region 914; sleeves 146. Head, hair, book and straps have zero skin-weight changes.
- Protected cloth/hand/finger/ankle/head/neck skin weights match exactly.
- Skeleton names/parents/binds/flags, animation graph references and procedural book/claw/neck metadata remain unchanged. Only conservative bone influence bounds are regenerated for the new paint.
- The existing PHYS block is byte-identical. No cape/cuff masses, springs, colliders, anchors or solver settings change.

The source model is compiled in isolated addon `invoker_rem_clothing46`. Its DATA string table receives the accepted Build 44/45 metadata string, preserving the high-precision book opening control samples and all other procedural controls without round-tripping other native DATA values through text. The string-table helper now supports the CSDK's Zstd-compressed KV3 v5 output as well as the original LZ4 format. The compiler's updated influence bounds are retained.

## Verification and limits

Twenty-one clips at nine times each: movement in four directions, crouching/crouch run, cast/ability, melee, dash, jump/airborne, double jump, standing and book transition/reading. Both versions use the same exported animation matrices; those matrices compare equal. For unique mesh edges longer than 2 mm, the audit counts edge-length ratios above 1.3 or below 0.7 versus rest. Counts below aggregate over all samples, so they are not counts of unique physical defects.

| Named region | High-distortion edge samples before | After | Worst sampled 99th-percentile extension before → after |
| --- | ---: | ---: | ---: |
| Lower shirt / waist | 20,248 | 17,634 | 2.643 → 2.406 |
| Shoulder shirt | 10,246 | 7,895 | 3.008 → 2.512 |
| Trousers | 16,041 | 13,321 | 3.000 → 2.601 |

These measurements establish a reduction in this offline comparison, not complete elimination or a native cloth simulation result. Seven before/after preview renders were generated for waist/backward run, trousers/crouch, shoulder/cast and reading. Waist before/after and the final trousers/shoulder views were visually inspected; the reading control remains fully open (>130-degree separation). All 2,290 resources parse, dependencies resolve, VPK CRC/hash and ZIP contents pass, and DMM2.3.0's critical-file predicate returns false/empty. No game or Mod Manager installation/settings were changed, and no upload was performed. Actual game graph, IK and native cloth simulation still need the user's test. Build 45 remains the clothing rollback; the reported intro hang is still unconfirmed.

## Outputs / rebuild

- `dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build46.zip` — VPK plus installation/test README
- `dist/young_invoker_rem_0.1.0-runtime-test.46-clothing-skin-stability.zip` — one-VPK private import
- VPK SHA256: `133dde16c6dd449e9cc7e45c9de0f21ad831e322f9dc8193a498fbda208d9d69`
- Reports: `v46_content_audit.json`, `v46_visual_review.json`, `v46_package_audit.json`, `v46_dmm_critical_check.json`
- Original reference inspection: `cloth46_{current,dota}_physics.json`, `v46_original_dota_body_strain.json`
- Previews: `assets/rigged/previews/v46_{before,after}_{waist,trousers,shoulder}.png`, `v46_after_book_control.png`

From project root:

```powershell
python scripts/survey_clothes_v46.py
python scripts/fit_clothing_weights_v46.py
python scripts/bound_clothing_weights_v46.py
python scripts/guard_waist_v46.py
python scripts/author_clothing_v46.py
python scripts/compile_clothing_v46.py
python scripts/stage_clothing_v46.py
python scripts/export_clothing_v46.py
python scripts/audit_clothing_v46.py
```

Then run `review_clothing_v46.py` in Blender background/factory mode, with isolated `BLENDER_USER_CONFIG` / `BLENDER_USER_EXTENSIONS` below `tools/blender-profile/clothes46` (the script reads the installed SciPy package if required). Check its log and JSON report, because Blender can return exit 0 after a Python error. Parse the full `staging/v46_compiled` tree with Source2Viewer CLI `--recursive --threads 4` into `reports/v46_all_resource_parse.log`, then `python scripts/package_clothing_v46.py`.

The guard script keeps an original `v46_bounded_weights_prefilter.npz` to make its own run repeatable. If regenerating the bounded trial itself, remove/replace that one known backup before rerunning the guard, so an older trial is not reused. For future cumulative work use Build 46 payload/source for the hero and Build 45 source for helper edits; retain critical-table omissions.
