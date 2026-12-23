# Test.26 — head turns toward the reading book

User requested that Invoker turn his head toward the center of the book during the raised-book idle. This build retains Test.25's native opening driver and changes only the head orientation channels of `weapon_to_occ_idle` and `out_of_combat_stand_idle`. Two changed clips, 2,158 total resources, 2,156 byte-identical to Test.25. The hero model itself, all geometry/bind/skin/morph/physics data, neck constraints, materials, native flex-driver flags, orbs, helper, voices and other animations remain byte-identical.

`author_book_gaze_v26.py` evaluates the actual compiled Test.25 book, applies its native translation-to-flex mapping and the unchanged neck point constraints, and calculates the area-weighted center of the book surface at every native sample. The head's local +Y is the face-forward axis; +X points up the head. An approximate eye origin of (0.081, 0.085, 0) metres in that head frame is derived from the face geometry. A shortest-arc rotation aims forward toward the center, iteratively accounting for the eye offset. Neck translation and orientation are not changed. Source-local head quaternions are recovered relative to `neck_0`, with their axis mapping checked against the original source clip.

The added head turn uses smoothstep over transition seconds 0.8–1.2. This avoids chasing the early toss/lift before the book settles. The reading loop continuously aims at the center as the native book bobs. Existing native graph transitions supply exit blending; no graph, camera aim settings or global head constraints are overridden. No separate eye motion is introduced. Native aim layers may affect the final in-game result, so the preview is not a live graph test.

The fast head steps early in the native lift (about 19 degrees per frame) are retained. The audit compares against those existing steps and rejects newly introduced large steps. It verifies that all source channels except head orientation are identical to Test.25, and that clip duration, sample count, skeleton, events, root motion, sync and sampling chains are preserved. The compiled review checks all 39 frames in each clip, requires the fully blended direction to land within 1 degree of the measured center, confirms improvement over the prior head pose and checks the loop endpoint. Rendered front/side/loop previews were inspected.

Current content addon: `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_book26`, matching game output. The patched Test.25 hero is copied verbatim. **Compile only the two clips with this build script; do not recompile the hero or lose Test.25's postcompile native driver registration.** No new graph or sampling skeleton is packaged.

Rebuild sequentially from the project directory:

```powershell
python scripts/prepare_book_gaze_v26.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts/author_book_gaze_v26.py
python scripts/compile_book_gaze_v26.py
python scripts/stage_book_gaze_v26.py
python scripts/export_book_review_v26.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts/review_book_gaze_v26.py
python scripts/audit_book_gaze_v26.py
python scripts/build_book_gaze_v26.py
```

Stop on failures and inspect Blender logs, since its exit status may still be zero after a Python exception. Preparation resets the isolated addon from Test.25. Authoring reads its compiled glTF under `assets/compiled_review`. Avoid importing animation helpers into scripts with conflicting global names (`q` is an existing quaternion helper).

Reports: `reports/v26_pose_review.json`, `v26_content_audit.json`, `v26_package_audit.json`, `v26_vpk_verify.log`. Config/source measurements: `config/v26_book_gaze.json`. Package manifest is beside the ZIP. Previous skin-space validation is reused only for the unchanged book geometry. No live game installation or publication was performed. Next step is the [in-game check](../dist/BOOK_GAZE_TEST26.md) for head aiming during the reading loop and blending out when moving, attacking or casting.

Final VPK SHA-256: `c703c5e50e8e51b85c6e983959ded69809c9c2423485894a1be548e081551eff`. ZIP contains the verified VPK; no resource dependencies are missing.
