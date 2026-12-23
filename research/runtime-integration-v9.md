# Custom-animation reintegration — test.9

Date: 2026-11-05. User tested both test.8 probes: A and B restore walking legs and reasonable jumps; disabling procedural processing in B makes little overall difference, with somewhat different left-arm motion and absent wing flaps. Chest, clothes, head and neck still look restrained/stiff. This narrows the main freeze to the custom animation path, but does not alone distinguish sampling skeleton, graph and IK faults.

## Research and concrete findings

The user supplied [Custom animation VmClip guide](https://deadlockmodding.pages.dev/modding-guides/Custom-animation-VmClip-guide). Its workflow calls for baking IK/weapon targets, retaining the destination clip's timing and events, respecting additive clips, and avoiding a packaged custom sampling skeleton unless needed for masks. Its partial-pose troubleshooting directly matches the reported failure.

The [Source 2 Viewer format support documentation](https://github.com/ValveResourceFormat/ValveResourceFormat/blob/master/docs/guides/format-support.md) distinguishes graph execution from glTF export: the latter does not apply model constraints. Its graph viewer solves graph IK. Earlier offline FK/mesh deformation checks therefore did not test the operation that can pull an animated limb back to a stale goal. The local graph definitions and viewer implementation were inspected as primary evidence, rather than assuming that compiled clips imply correct runtime poses.

Rem's actual stock main graph has two-bone IK for `ankle_L`, `ankle_R`, `hand_L`, `hand_R`, reading goals `leg_L_IKTARGET`, `leg_R_IKTARGET`, `weaponHand_L`, `weaponHand_R`. The custom actions had large goal/effector discrepancies: max per-action errors include about 0.37 m in run 1, 1.00 m in run 6 and 1.17 m in Tornado. These are source-space pose errors, not a proven measurement of the live final pose. A direct missing-bake defect is established.

The stock graph also follows `weaponPivot` to `spine_3` in translation and `weapon` to `attachHand_R` in rotation/translation. Those parent transforms are aligned before the hand goals are baked. Retiming is performed first, then goals are recomputed at final sample times; simply interpolating separately baked goal tracks left centimetre-scale FK/goal mismatch.

## New integration

- Geometry, materials, physics and hero model are byte-identical to the user's working test.8 A. No model recompile or geometry change is introduced.
- The main/control/aim/melee/UI graphs and sampling skeleton resolve from the installed game. **No `.vnmskel_c` is packed.** A matching stock skeleton source is used only inside the isolated compiler addon.
- Thirty existing Rem idle/directional run slots receive Persona clips. Six source runs are distributed across directions. The selection is directional, not randomized by a replacement locomotion graph.
- Seven ranged variants use three small graph overrides in total: the two existing ranged leaf graphs and the in-air jump leaf. Only five `shoot_idle` clip nodes per ranged graph become seven-way selectors, retaining shot reset/reverse signals and existing game seed control. The in-air leaf replaces only its `jump_air` clip; ground jump and melee stay stock.
- Thirty-eight clip resources preserve destination frame count, duration, additive flag and events. Seventeen unique DMX sources are resampled onto those timing contracts. In particular, ranged fire remains additive relative to its first frame, matching the original slot.
- Four IK goals and the two weapon follow relationships are baked into the clips. The root remains unscaled; unit conversion is applied to translations rather than animated root scale. A compiler rejection of exported unit scale was corrected before packaging.
- Existing sixteen dragon-life guide rotations are baked into idle/run/ranged/jump clips. This uses the original sampled bones and existing model morph constraints without adding a runtime layer or a new bone mask.
- Lil Helper orbs, icons, the short tail and procedural rig remain as in A. Separate facial event overlays remain suspended. Closed-mouth geometry is retained. Persona idle/run hand poses retain the claw; untouched stock actions may change finger posture.

This is a custom-animation test candidate, not another stock-only probe and not an in-game verified fix.

## Rebuild

1. Run Blender on `assets/rigged/invoker_runtime_v6.blend` with `scripts/bake_runtime_ik_v9.py`. It saves `assets/rigged/invoker_runtime_v9.blend`, preserving v6.
2. `python scripts/prepare_v9_plan.py` creates isolated addon `C:\dev\tools\Reduced_CSDK_13\content\citadel_addons\invoker_rem_v9` and `config/runtime_v9_plan.json` from current installed clip templates.
3. `python scripts/prepare_v9_leaf_graphs.py` prepares three narrowly modified leaf graphs with their original variation identifiers retained.
4. Run Blender on v9 with `scripts/export_v9_timed_clips.py`. Mesh evaluation is disabled during source pose sampling; no geometry is exported or changed.
5. `python scripts/normalize_v9_root_scale.py` (idempotent compatibility cleanup) and `python scripts/bake_v9_dragon_guides.py`.
6. `python scripts/build_v9_candidate.py` compiles, checks timing/events/additive flags and stock skeleton order, copies the working A model, stages 112 resources (including seven compiler-generated non-additive companions) and packages/CRC-verifies test.9. The complete dependency audit caught these companions missing from the first staging pass; they are included before delivery.
7. Export selected compiled model animations with `staging/v9_review_game/gameinfo.gi` so the review loader resolves this candidate's overrides first. Run Blender with `scripts/audit_v9_ik_compiled.py` to check compiled goal/effector and weapon-follow relationships at actual clip sample times.

Reports: `v9_ik_goal_bake.json`, `v9_timed_exports.json`, `v9_baked_dragon_guides.json`, `v9_compiled_ik_audit.json`, `runtime_test9_audit.json`, `runtime_test9_vpk_verify.log`, `runtime_test9_package_audit.json`. Compiler logs are `v9_*_compile.log`. Check actual diagnostic summaries, not process exit status alone.

## Retest and limits

Close the game, disable both test.8 builds and older Invoker replacements, enable only test.9 among Rem replacements, restart, and inspect idle → forward run → strafe/backward run → stop. Then test primary fire, first and second jump, casts, quick/heavy melee and abrupt turns. Compare body motion, head/neck response, planted feet, grip, wing motion and garment response against A.

If movement still freezes, keep A as the working baseline and isolate clip overrides from the three leaf graph overrides. Do not describe compiled IK checks or package health as an observed live fix. Head/chest/clothing aesthetics, action expression recovery, physics contact and permanent claw behavior outside custom idle/run still require further review. No live installation or publication was performed.
