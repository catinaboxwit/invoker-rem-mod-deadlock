# Heavier dragon and one Persona additive attack

The user confirmed test.15 worked, then requested 2× dragon weight and one Persona attack over the default ranged attack. Test.16 retains that successful model and its stable native simulation topology.

## Physics

Only the final `iv_tail_skin_0` ClothChain mass changes. A direct authored 8→16 probe produced approximately 4× effective mass on the six generated body support nodes. The final authored value is 8√2 = 11.3137085. Compiled inverse masses for `$cciv_tail_skin_0_0` through `_5` halve to the precision of Source2Viewer's six-decimal dump. The apparent rounded ratios span 1.9375–2.03846; these tiny inverse masses lose precision in text. All other inverse masses and node integrators, segment length locks and rod intervals match test.15 exactly. No gravity, stiffness or attraction changes are folded into the requested mass adjustment.

## Firing clip

`Invoker_Ranged_01`, sourced from Persona `attack_anim`, supplies the first 16 native 30 Hz frames. Right clavicle, arm, hand and finger rotation deltas blend into the stock `shoot_idle` additive pose at 65% with a smooth zero-to-zero envelope. Duration stays 0.5 seconds. Stock recoil/body motion, clip events, sampling flags, native 128-bone sampling skeleton reference and graph connections remain intact. Right weapon/hand targets are rebaked for the gesture using Rem's pre-IK FollowBone relationships. Left arm and legs receive no custom gesture.

Blender's glTF-imported joint axes differ on certain translation controls. The compiler preparation therefore preserves native stock position curves directly from the original decompiled DMX except `weaponPivot`, `weapon`, `weaponHand_R`, which intentionally carry the rebaked right-hand goal. This caught and fixed a roughly 2.2 cm axis-permutation error in `weaponHand_L`. The clip uses `RelativeToFrame`, first frame 0, with no separate additive reference. No replacement sampling skeleton is packaged. A briefly explored bind-reference file is unused and excluded from the package.

The existing compiled stock-spin jump override remains byte-identical. No new graph override is added. Two resources are added: `models/heroes_wip/familiar/clips/shoot_idle.vnmclip_c` and its generated `shoot_idle.vnmclip+non_additive.vnmclip_c` companion. Among the existing 73 resources, only the main model changes for mass. Other Persona run and attack variant replacements remain disabled.

## Checks and review limitations

- `reports/v16_compile_audit.json`: actual mass change, unchanged locks/rods/integrators, model skeleton/graphs/metadata and additive timing/events/sampling layout.
- `reports/v16_compiled_shot_audit.json`: measured extra upper-arm/lower-arm/hand motion about 73.33°/26.11°/25.92°, zero extra gesture at boundaries. Outside gesture/goal bones, local differences stay under 0.14 mm and 0.056°. Foot positions are identical when composed over bind, idle and running. Right-hand goal-error increase is under 0.003 mm and left under 0.194 mm relative to the same stock pose emulation. glTF's sampling-bind reference is stripped before composing over idle/run. The left target has a large absolute error in the bare sampling-bind check, including stock; idle/run composition errors are much smaller (about 1.6/11.4 mm). These are relative regression checks, not complete live IK validation.
- `reports/v16_package_audit.json`: all 15,060 vertices, triangle indices and weights exactly unchanged; 75 compiled resources, full reference closure, single-VPK ZIP and verified VPK CRCs/hashes.
- `assets/rigged/previews/v16_compiled_shot_00.png` and `_07.png`: compiled gesture composed over stock idle; no live graph or cloth simulation.

Source2Viewer checks stock VPKs before loose game search folders. The final motion audit therefore exports from `reports/v16_review.vpk` directly, with `--vpk_filepath models/heroes_wip/familiar/familiar_wip.vmdl_c`; packaging asserts this review VPK is byte-identical to the delivered VPK. Merely placing a loose replacement first in gameinfo is insufficient to prove a canonical stock clip override loaded. Compiler steps force clips and sampling source with `-f`, rather than accepting a stale skipped output.

## Rebuild / resume

1. `python scripts/prepare_persona_shot_v16.py`
2. Run Blender on `assets/rigged/invoker_runtime_v15.blend` with `scripts/export_persona_shot_v16.py`, using the project Blender profile. Saves `assets/rigged/invoker_persona_shot_v16.blend`.
3. `python scripts/compile_persona_shot_v16.py`
4. `python scripts/stage_shot_v16.py`
5. Pack staged resources to `reports/v16_review.vpk` using `package_dmm.pack`. Export compiled model/animations from that VPK into `assets/compiled_review/v16_persona_shot.gltf`, filtering `shoot_idle,weapon_stand_idle,weapon_run_n` and using `staging/v16_review_game/gameinfo.gi` for stock dependencies.
6. Run Blender with `scripts/audit_persona_shot_v16.py`, then `python scripts/build_persona_shot_v16.py`. Optional compiled pose renders: `scripts/render_persona_shot_v16.py`.

SDK source addon: `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_shot16`; compiled output in matching `game` addon. Final staged payload: `staging/v16_compiled`. Final import ZIP: `dist/young_invoker_rem_0.1.0-runtime-test.16-heavy-dragon-persona-shot.zip`.

No installation into Steam, upload or publication was performed. Test.16 requires in-game confirmation, especially actual heavy-body response and whether the live firing layers expose the new casting arm. Keep test.15 as rollback. If upward flop persists, inspect forces/attraction and collision during live turns before increasing mass further.
