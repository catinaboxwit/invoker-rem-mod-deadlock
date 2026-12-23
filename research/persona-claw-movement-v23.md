# Test.23 checkpoint — 2026-11-06

User confirms test.22 looks good, requests the Persona idle casting claw with correct separate fingers, then Persona movement over Rem's default walk/run. Final build: `dist/young_invoker_rem_0.1.0-runtime-test.23-persona-claw-movement.zip`. No installation/publication; live test pending. Test.22 is rollback.

## Right hand

The initial fitting in `build_invoker_rem.py` merges Persona pinky weights into Rem's ring controls. Giving the old fitted fingers independent rotations alone left the ring/pinky too close. The final implementation restores a uniformly fitted Persona hand and its original source skin weights, blended into the existing wrist. Sixteen private render joints `iv_hand23_finger_*` preserve all five fingers, including the pinky metacarpal. Existing 398 bones/parents/bind frames are preserved; total 414 render bones. Sampling remains the original 128-bone stock skeleton; no sampling skeleton is packed.

Source: `assets/invoker_persona/full/invoker_kid.gltf`; actual idle: `assets/invoker_persona/idle_reference/invoker_idle.gltf`, `idle_anim` frame 0. Uniform hand fit is target hand bind × scale .44 × inverse source hand bind. The 524 source vertices containing right-hand/finger weights use that transform, blended with the existing fit for wrist/forearm influences. Geometry and weights outside that region are unchanged. All five original finger weights are restored onto private controls; no pinky-to-ring merge remains.

Sixteen compiled `CParentConstraint`s copy each idle finger frame relative to the animated hand_R. Both translation and rotation come directly from the actual Persona idle, preserving the complete pose during other animations. Parent targets use Source Euler pitch/yaw/roll and native Source-unit positions. `v23_hand_source_match.json` compares the actual compiled constrained surface against the original evaluated Persona idle surface in palm space: 490 compiled vertices versus 489 original vertices, maximum bidirectional distance **5.68085e-6 m**. The slight count difference comes from compiled split vertices. This check reconstructs the actual compiled constraints in Blender, not the game graph.

Native DMX positions/weights are source-vertex indexed, while normals and faces are face-corner indexed. Update every corner using `position$0Indices`; indexing normals directly by source vertex affects unrelated corners. The final source does this correctly. Hand refitting also regenerates the body morph atlas, which must be staged from the new compiler output rather than retaining the old same-path texture. All non-hand source positions/weights, head/garment/book compiled primitives and full cloth physics compare unchanged.

The original orb attachment is retained. Conservative sphere clearance around the orbit is positive with the new hand; idle review measures about .07477 m. Particle models, effects and lights are byte-identical to test.22.

## Movement

The overlay uses original `run_anim` frames 0..32 relative to original Persona idle, retargeted to the unchanged Rem rig. It affects spine_0..3, neck/head, right clavicle, upper/lower arm and hand. Strengths: torso .60, right arm .55. The cycle is closed with quaternion drift correction and three circular binomial passes, then mapped coherently onto each stock 19-frame/.6-second stride. It does not compress an entire long run variant into a short slot. One gait family is shared across directions.

Only orientation channels for those bones and the resulting right-hand/weapon targets change. Native stock DMXs are edited directly, preserving root, leg/foot channels and native translation tracks. After composition, weaponPivot follows spine_3 position, weapon follows attachHand_R, and weaponHand_R follows the new FK hand pose. The left-hand target is independently rooted and unchanged. The native target bake error is near numerical zero. Rem's graph/IK resolves the targets at runtime.

Twenty-four directional overrides: weapon_run, ability_run and item_run × eight compass directions. Center/standing clips are untouched. Normal Rem footwork, stride timing, root motion, sync tracks, footstep events and model-space sampling contracts are preserved in the actual compiled clips. No main, aiming, melee or sampling-skeleton overrides are added. This is Persona torso/right-arm movement composed over working Rem locomotion, not a replacement of the complete leg gait. It avoids reinstating the broad rejected test.9/10 motion set.

The user's [animation guide](https://deadlockmodding.pages.dev/modding-guides/Custom-animation-VmClip-guide) was rechecked for timing/IK guidance. The local Valve DMX and compiled clip data are the actual timing/attachment contract. Source2Viewer's [format support notes](https://s2v.app/ValveResourceFormat/guides/format-support) describe the compiled animation/skin exports used for review. No complete game-graph or Rubikon execution is claimed.

## Build and checks

Isolated addon: `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_claw23`, matching game directory. Plan: `config/runtime_v23_plan.json`.

1. `prepare_claw_motion_v23.py` copies confirmed test.22 sources/payload and compile-only stock skeleton sources.
2. Blender opens `assets/rigged/invoker_garments_v21.blend` and runs `author_claw_motion_reference_v23.py` to recover original weights, uniform fit, finger frames and movement deltas.
3. `author_native_claw_v23.py` patches a copy of test.22's orb-free DMX and always starts ModelDoc from test.22, preventing repeated constraints/bones.
4. `author_movement_overlay_v23.py` edits native stock DMXs; `compile_claw_motion_v23.py` compiles model, compile-only sampling skeleton and 24 clips. Require `0 failed`; compiler exit 0 alone is insufficient.
5. `stage_claw_motion_v23.py` stages baseline plus hero, any changed generated morph atlas and 24 clips. `export_claw_review_v23.py` exports actual compiled candidate and baseline motions; `probe_compiled_claw_v23.py` saves current model/physics snapshots.
6. Blender runs `review_claw_movement_v23.py` and `verify_hand_source_v23.py`; `audit_claw_motion_v23.py` checks compiled/native contracts.
7. `build_claw_motion_v23.py` checks dependencies, all packed bytes, VPK CRC/hash and single-VPK ZIP.

Final payload: 2,179 resources. Hero and body morph atlas changed; 24 stock clip paths added; 2,153 test.22 resources byte-identical. All 1,973 Invoker voice resources, orb/helper models and FX, book/straps, double-jump resources and original gameplay graphs are unchanged. Full native cloth data compares exactly to test.22. Source hand frames are checked against compiled constraint hashes/quaternions/offsets. Offline pose review samples 259 stand/run/ability/item/shoot poses, keeping all five distal joints separate. Front/back hand and four run-phase renders were inspected.

Reports: `v23_content_audit.json`, `v23_pose_review.json`, `v23_hand_source_match.json`, `v23_movement_authoring.json`, `v23_staging.json`, `v23_package_audit.json`, `v23_vpk_verify.log`. Preview renders contain FK poses plus reconstructed model constraints; native cloth, deferred particles and full gameplay graph are not executed in those images. Live acceptance still needs directional transitions, shooting/casting during movement, left-arm IK/book grip and absence of finger artifacts. User-facing instructions: `dist/PERSONA_CLAW_MOVEMENT_TEST23.md`.
