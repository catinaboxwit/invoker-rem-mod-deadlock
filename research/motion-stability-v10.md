# Motion stability — test.10, 2026-11-05

User reports test.9 remains visually similar, with glitchy motion resembling triple speed/frame skipping. The double jump attempts the custom Invoker spin. That confirms at least one custom path is live; test.9 was not a successful animation fix.

## Defects identified

Test.9 normalized each entire source action onto the destination duration. Source run variants 2 and 3 contain 144 frame intervals (4.8 s), but Rem's normal directional slots contain 18 intervals (0.6 s): 8x compression. The 697-frame idle loop was also compressed into short center/standing slots. This misapplied the timing-contract advice in the [user's guide](https://deadlockmodding.pages.dev/modding-guides/Custom-animation-VmClip-guide), which warns that long sequences in short slots produce fast playback. Matching output metadata alone does not produce a suitable source motion window.

Different forward run styles were assigned to directional slots in a synchronized 2D blend. Their gait phases, pelvis heights and hopping sections did not agree. A compiled comparison measured over one metre of disagreement between directional marker poses. These are inappropriate directional blend inputs.

The previous planted/retargeted run also has genuine abrupt changes at authored native keys: sampled run 1 has ankle orientation changes around 1.62 radians in one frame. The earlier unplanted source also has sharp motion, so the foot-plant solver is not the sole origin. The raw Tornado pelvis has a sharp orientation step. Prior validation sampled goal alignment at native keys but did not check intervening motion, loop seams or cross-direction pose agreement.

## Repair

`config/runtime_v10_plan.json` defines short source windows rather than treating an entire source sequence as one cycle:

- One complete run-1 stride is shared by every normal direction slot. This deliberately suspends the other five styles until a variation system can select a whole gait family without blending mismatched styles between directions. All six original source actions remain preserved.
- Idle uses a short native-rate source segment and removes endpoint drift for cyclic continuity. Ranged uses its first 0.5 s active gesture at source rate; seven gesture variants remain routed. The long recovery is not accelerated.
- Integer source keys are cached and interpolated using quaternion SLERP, with explicit hemisphere continuity and linear export keys. Cyclic translation/rotation drift is corrected. A four-pass binomial temporal filter suppresses frame-level retarget/plant spikes while retaining low-frequency gait motion; it is circular for loops.
- IK goals and weapon-follow transforms are recomputed after all filtering. No goal track is independently smoothed away from its FK endpoint.
- Tornado limb poses remain, but its glitchy pelvis track is replaced by a continuous vertical-axis full turn over 0.65 s with smooth acceleration/deceleration, followed by a hold. Rotation is on pelvis, preserving the gameplay/camera root. The original first jump remains stock and the air clip does not loop.
- Idle/run dragon guide tracks use a closed ping-pong sample window, preventing a short body loop from abruptly resetting a longer guide sequence.

The model is still byte-identical to the working test.8 A model. The stock sampling skeleton and main/control/aim/melee graphs remain in use; only the same three small ranged/in-air leaves are overridden. There is no custom `.vnmskel_c` in the payload. Facial event overlays remain suspended; untouched stock actions can still change claw/neck poses.

## Verification

`scripts/audit_v10_continuity.py` compares compiled test.9 and test.10 clips at approximately 60 Hz, including samples between native keys. It measures marker displacement/rotation per step, pose discontinuity at loop wrap and disagreement between north/east/west run poses. It does not execute the game graph, server synchronization or physics. The continuity audit uses review-only quaternion hemisphere normalization; q and -q are the same keyed rotation, and shortest-arc interpolation must not be confused with a pose flip. Original compiled bytes are unchanged by review preparation.

The repaired run directions have zero measured pose disagreement. Run and idle loop seams close within the audit tolerances, without teleporting at wrap. The continuous jump passes the angular-step check. `v10_compiled_ik_audit.json` checks the four IK and two weapon relationships at compiled native sample times. `runtime_test10_package_audit.json` verifies 112 resources, 38 clip replacements, seven additive companions, three leaf overrides, no custom sampling skeleton, no missing dependencies, and the correct second-jump node. VPK hashes/CRCs and ZIP content pass. In-game acceptance remains unconfirmed.

The attempted headless VRF library build could not resolve its local NuGet dependencies; no graph-execution harness was produced. Do not claim that the graph itself was executed by these offline checks.

## Rebuild/checkpoint

Source scene: `assets/rigged/invoker_runtime_v9.blend`, unchanged. The v10 motions are generated by the exporter recipe; there is no separately saved v10 Blender scene.

1. `python scripts/prepare_v10_plan.py`
2. `python scripts/prepare_v9_leaf_graphs.py --plan config/runtime_v10_plan.json`
3. Blender, opening v9 source: `scripts/export_v9_timed_clips.py -- --plan config/runtime_v10_plan.json`
4. `python scripts/normalize_v9_root_scale.py --plan config/runtime_v10_plan.json`
5. `python scripts/bake_v9_dragon_guides.py --plan config/runtime_v10_plan.json`
6. `python scripts/build_v9_candidate.py --plan config/runtime_v10_plan.json`
7. Export compiled animations from the v10 addon using `staging/v10_review_game/gameinfo.gi` into `assets/compiled_review/v10_persona_motion.gltf`, then run Blender with `audit_v9_ik_compiled.py -- --plan config/runtime_v10_plan.json` and `audit_v10_continuity.py`.
8. `python scripts/audit_v9_package.py --plan config/runtime_v10_plan.json`

Outputs: `dist/young_invoker_rem_0.1.0-runtime-test.10.zip`, matching VPK and manifest. Reports: `v10_timed_exports.json`, `v10_run_source_comparison.json`, `v10_compiled_ik_audit.json`, `v10_continuity_audit.json`, `runtime_test10_audit.json`, `runtime_test10_package_audit.json`, `runtime_test10_vpk_verify.log`. Earlier packages and source scenes are preserved. No live install or publication occurred.

Next: obtain live test.10 pace/continuity observations. If stable, restore the remaining run styles through a coherent gait-family selection scheme, then revisit full attack follow-through, facial event overlays and detailed garment/neck/dragon review. Do not reactivate the mismatched per-direction variation mapping or compress complete long sequences into one short loop.
