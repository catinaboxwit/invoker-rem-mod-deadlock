# Test.28 — Quas color, raised book and shallower head turn

User confirms **Test.27's book opening works in game**. Requested changes: black projectile visuals should match Persona Invoker colors; open book should sit closer to the face and clear the visible hand; head should look toward the pages instead of sharply down.

The isolated addon copies the confirmed Test.27 rig into `C:/dev/tools/Reduced_CSDK_13/{content,game}/citadel_addons/invoker_rem_book28`. No new book bones or opening route are introduced. Only the existing pose-space output translations change, adding a smoothstep lift during opening. Orientations and default closed outputs are identical. At the reference reading frame the lift is 0.18 m along model up, converted into `pillow_1` local coordinates so it follows the carry motion. An initial 0.105 m lift still left the sampled hand about 5.2 cm above the center plane. The final lift yields a minimum gap of about 0.01176 m below that plane over all 39 resting samples. This is a sampled plane-clearance measure, not an arbitrary-pose collision guarantee.

Head aim is authored from the original pre-gaze native head pose, aiming toward the actual raised book's area-weighted surface center. Head local +Y faces forward; +X points up the face. A geometry-derived approximate eye offset is retained. The target orientation keeps the eye line upright and caps downward pitch at 20 degrees. With the raised target, the actual compiled reading loop ranges about 2.27–11.72 degrees downward, rather than Test.27's 22.22–30.91 degrees. The transition blends over seconds 0.8–1.2. All source tracks except head orientation are unchanged in the two clips; timing, root motion, events, sync and sampling remain exact. The original point constraints and shortened neck are unchanged.

Projectile diagnosis: no enabled VPK collision was found on the Familiar tracer overrides or imported Quas textures. The current root/tracker has no renderers of its own and still publishes the child CP3 contract used by the three overridden visual adapters. The imported colors and texture bytes are intact. Decoding `aircraft_blue.vtex_c` showed a black corner (0,0,0) with alpha 255 everywhere, and a blue center. The second glow renderer did not explicitly request additive blending. Such an opaque black RGB background can become a black patch under alpha blending. This is a concrete reason to make blending explicit; it does not establish every detail of the observed live failure.

`prepare_reading_fx_v28.py` copies the final 22 Test.17 source particles into the isolated addon. It retains the original Quas color initializers, color interpolation, textures, sprite animation, size, lifetime and control points. All 19 sprite/rope renderers explicitly use ADD blending, white color scale, self-illumination 1 and diffuse contribution 0. Dota global-light/FOW tint dependencies are disabled. Renderer float inputs are expressed as typed literal providers instead of depending on legacy numeric defaults. Existing overbright and radius values are preserved. The two deferred-light renderers are unchanged. The current [Deadlock base renderer schema](https://s2v.app/SchemaExplorer/deadlock/particles/CBaseRendererSource2) documents these color, self-illumination, diffuse and blend fields.

Textures remain byte-identical to Test.27 and the imported Dota sources, including sprite-sheet metadata and trailing pixel data. Native tracer root/tracker, gameplay data, projectile speed/damage and hit behavior are not overridden. Existing hand orb and helper effects are unchanged.

The compiled model retains the confirmed 425-bone render rig, original bind frames/parents and procedural flags. Only pose-space translations differ in its DATA metadata; non-DATA blocks except compiler provenance are identical. PHYS is identical. The two idle clips change only head orientation. All remaining differences are the 22 rebuilt projectile collections. Total: 2,158 resources, 25 changed and 2,133 unchanged from Test.27. No additional graph, sampling skeleton or texture resources are packed.

Rebuild sequentially, stopping on failures:

```powershell
python scripts/prepare_reading_fx_v28.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts/author_reading_pose_v28.py
python scripts/compile_reading_fx_v28.py
python scripts/stage_reading_fx_v28.py
python scripts/export_book_review_v28.py
python scripts/inspect_reading_model_v28.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts/review_reading_pose_v28.py
python scripts/audit_reading_fx_v28.py
python scripts/build_reading_fx_v28.py
```

Preparation resets the addon from Test.27. The compiler accepts `--pose-only` to rebuild only the model and clips after a pose adjustment if the particle sources have already compiled successfully. Inspect Blender logs because exceptions may still exit with status zero. Reviews check all 39 reading samples, hand vertices within the projected book footprint, actual skin motion, opening/hold timing and head pitch. Rendered poses bake reconstructed constraints and verify geometry after re-evaluation so FK curves cannot reset the preview.

Reports: `v28_content_audit.json`, `v28_pose_review.json`, `v28_package_audit.json`, `v28_vpk_verify.log` in `reports/`. Source settings: `config/v28_reading_pose.json`, `v28_skeletal_book.json`, `v28_projectile_color.json`, `runtime_v28_plan.json`. Front and side previews were visually inspected. No native particle simulation or complete live game graph test was performed; the next step is the [in-game color and reading-pose check](../dist/READING_QUAS_COLOR_TEST28.md). No live installation or publication was performed.

Final VPK SHA-256: `dc415574af604f988adb1d0082e1c7867e2a0ef0b89e779779f74624aeda3f66`. The ZIP contains exactly the verified VPK; missing dependencies: zero.
