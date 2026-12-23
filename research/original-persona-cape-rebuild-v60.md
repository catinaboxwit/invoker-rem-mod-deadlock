# Build 60: original Persona cape reconstruction

November 14, 2026. Based on Build 59; compiled and packaged for a runtime test. Not installed, published, or tested in Deadlock.

## Result and scope

Replaced the previous active cape system with fresh original Invoker Persona assets recovered from Dota. This includes the long cape, shoulder collar, rear bow/ribbons and front tie. The old `Invoker_Cape` render object and its active cloth chains/guards are removed. The corresponding cloth faces are removed from the old shoulder object; rigid decorations and waist pieces remain. The new objects are `PersonaCape60_Main` and `PersonaCape60_CollarBowTie`, using 3,046 original triangles and a fresh `personacape60` material/texture namespace.

The old shared cape atlas remains in the package because retained accessories and the separate belt still use it. The replacement cape does not use that old material. Legacy cape bone names may remain as unused compatibility entries; none have active cloth controls or rendered vertex weights.

Body, sleeves, hair, belt, book, orbs, helper, animation resources, particles and voice retain Build 59 assets and behavior. The hero and its generated morph resource change; five cape material/texture resources are added. **2,288 existing compiled resources are byte identical to Build 59.** No shared default textures are added to the override package.

## Reconstruction

Fresh source meshes/material came from `E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk`. The original body model owns the cloth data; the cape and shoulder item models supply render meshes and weights. The local ValveResourceFormat source CLI was built in Debug because the older bundled CLI could not recover the cloth source correctly. Original proxy DMXs and decoded source data are under `reports/build60/recovered` and `reports/cape_transfer`.

The reconstruction uses anatomical frames fitted to the accepted Rem skeleton, with transverse scale 0.44 and segment length alignment. Proxy points, skin bind frames, render vertices and split normals pass through the same coordinate transformations. Original UVs and triangle topology remain on the replacement pieces. Mesh bindings use transform names rather than assuming that DMX joint and base-state array indices coincide.

| Region | Proxy points | Pinned | Moving | Original rod records | Output bones |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rear bow | 12 | 2 | 10 | 33 | 3 |
| Cape panels | 36 | 8 | 28 | 90 | 10 |
| Collar | 26 | 4 | 22 | 88 | 8 |
| Front tie | 15 | 3 | 12 | 49 | 2 |
| Total | 89 | 17 | 72 | 260 | 23 |

Recovered source elements, original regional damping/attraction maps, 110 soft offsets and two weighted fit matrices are present in the compiled result. The original collar proxy has five influences and retains them; render meshes use four. Gravity signs are preserved, including the collar's upward bias; acceleration values are scaled by 0.44. A staging check restores exact source per-point coefficients after compiler interpolation. Compiler-generated constraints and indices are retained rather than transplanting Dota PHYS bytes.

Ten original tail bones are added. The existing thirteen collar/bow/tie bones are refitted. The first 283 existing model bones retain their exact index order; the AG2 sampled 128-bone prefix stays intact. New descendants first appear at index 291, so the entire old 357-bone prefix is **not** index identical. Existing names/parents and their relative order are retained, and named non-cape binds are checked. Exported non-cape surface poses match exactly across the tested animations.

## Body clearance

Three cape-only torso capsules use collision mask 8. Their radii and fore/aft centers are fitted to fixed central torso vertex patches over thirty raw animation poses; arms and broad lateral geometry are excluded from the fit. Final radii are approximately 17.27, 16.16 and 16.62 cm. The original attachment points stay fixed even where they sit inside a guard. All 72 moving cage points are moved outside the fitted guards with an 8 mm rest margin. Rear cloth exits toward the back; the tie exits toward the front.

The maximum local proxy adjustment is approximately 18 cm. Original soft-offset and fit-matrix frames are transported with the cage, and their corrections are carried into the render skin through its original weights. This maintains the original offsets between cloth layers. It does not flatten all render surfaces against a common collision shell. Existing non-cape controls, rigid physics and the shared floor guard remain.

The final compiled rest-pose check finds a minimum moving-point gap of 0.007999924 m, within floating point tolerance of 8 mm. This measures the proxy cage against these capsules at rest. It does not prove that every render vertex stays outside the body during motion, or that cloth layers cannot intersect each other. No new self-collision mechanism has been invented; the original cape does not provide one to transfer.

## Verification and limits

- All 2,295 compiled resources parse. Payload and stock resource references resolve.
- All VPK entries match the staged bytes; packed review and distribution VPKs match. VPK CRC and both ZIP contents pass.
- DMM 2.3.0's production critical-path detector finds no critical paths.
- 189 exported animation pose samples remain finite. Nine protected non-cape primitives have zero measured position and skin-weight error against Build 59.
- The 552 original outer-panel triangles are identified through source UV correspondence, allowing 0.001 tolerance for normalized-integer to half-float UV quantization. Raw skeletal edge length ratios range from 0.155 to 1.989; the 1st/50th/99th percentiles are 0.626/1.000/1.446. These are deformation diagnostics, not native cloth results or a claim of improvement over Build 59.
- Nine final opaque compiled previews were inspected: front/back/side idle, forward/backward running, crouch, casting, melee and reading. Original texture placement and separate garment pieces render. Crouch and melee still show substantial folding/flaring; some cloth/body or layer intersections remain in raw skeletal poses.

**Native cloth motion is unverified.** Blender and the standalone viewer do not execute Deadlock's solver, capsule response, cloth integration or native wind. The new cape relies on its reconstructed proxy physics in game. The package is a concrete reconstruction candidate, not a guarantee of zero clipping, jitter or identical Dota motion. Existing global performance presets can also change cloth behavior.

Final images: `assets/rigged/previews/v60_*.png`. The standalone viewer `/api/builds` reports 60 as latest; use **Refresh latest**. This checks discovery, not browser visual interaction or live cloth simulation.

## Rebuild and outputs

Configuration: `config/runtime_v60_plan.json`, `config/v60_clearance_fit.json`.

The fresh extracted inputs and recovered DMXs must already exist. Run the Python scripts from the project root:

```powershell
python scripts/author_persona_cape60.py
python scripts/compile_persona_cape60.py
python scripts/stage_persona_cape60.py
python scripts/export_persona_cape60.py
python scripts/audit_persona_cape60.py
```

`scripts/fit_persona_cape60.py` can regenerate the clearance fit from an initial compiled export. Its saved `reports/build60/clearance_fit_basis.json` keeps repeated fitting tied to the same original capsule basis. If changing the fit, rerun authoring, compile, stage, export and audit. Do not refit from a different basis silently.

Render `scripts/review_persona_cape60.py` with Blender 5.2 in background using the isolated `tools/blender60-profile` user directories. Then parse the full staged tree with the bundled CLI and write `reports/v60_full_parse.log`:

```powershell
.\tools\cli\Source2Viewer-CLI.exe -i staging\v60_compiled --recursive --stats --threads 4 > reports\v60_full_parse.log 2>&1
python scripts/package_persona_cape60.py
```

The human visual assessment is recorded in `reports/v60_visual_review.json`; a rerender regenerates the machine part of that report and requires another inspection.

- Mod-manager ZIP: `dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build60.zip`.
- Runtime VPK/ZIP/manifest: `dist/young_invoker_rem_0.1.0-runtime-test.60-original-persona-cape.*`.
- Both ZIPs carry the same VPK bytes; the `mod-site` variant adds a readable installation/test README and a shorter VPK filename. No upload occurs by creating it.
- VPK SHA-256: `69b34976f96b352dee5437cc39e9220ce1afd14b64202117038c78e85a02dcab`.
- Evidence: `reports/v60_content_audit.json`, `v60_staging.json`, `v60_visual_review.json`, `v60_package_audit.json`, `reports/build60/authoring.json` and `rest_cage_clearance.json`.

To test, fully close Deadlock, disable older Invoker/Rem replacements, import Build 60 as a fresh local mod, enable it and restart. Inspect idle settling, turning, walking/running in both directions, crouch, casting, melee and floor contact. Neither the installed game addon nor the manager profile was changed here.
