> **Failed live test / superseded by Test.33:** User reports vertical calf/texture stretching and continued toe stance. Offline FK review did not execute late ankle IK. Use Test.33, which restores original limb translations and updates the virtual IK targets; see the project RESUME.md.

# Test.32 — Persona posture on the compatible Rem rig

User wants the Persona's flat-footed, more upright posture rather than Rem's toe-standing animal legs, while retaining functioning character animations.

## Implementation

The actual original Persona `idle_anim` frame zero is measured from `assets/invoker_persona/idle_reference/invoker_idle.gltf`. The reference uses recovered native joint frames, not Blender's imported display bone axes. The baseline compiled body is unchanged between Test.30 and Test.31; the existing compiled Test.30 scene is therefore valid for the initial anatomical comparison.

Reference report: `config/v32_posture_reference.json`. Rem's neutral calf length is about 0.1206 m, versus 0.2825 m for the uniformly scaled Persona. Rem's neutral ankle-to-ball direction points about 44–50 degrees downward; the Persona direction is about 6.5 degrees. The retarget uses the actual Persona hip offsets, upper/lower leg lengths, foot length and spinal segment directions. The pelvis lift is derived from the two reference pelvis heights (about 0.0965 m).

The original render model, skin/bind, 128-bone sampling skeleton and all graph resources remain byte-identical. Pose data is retargeted in 107 full-body clips. Fourteen native additive clips are retained. The original non-additive helper resources used by additive clips are retained too. The existing custom double-jump resource is retargeted at its original path, so the animation route remains active.

Each clip retains its original times, frame count, duration, root channels, root-motion metadata, events, sync track, float channels and sampling contract. Spine rotations receive a reference-based posture bias in 48 standing, locomotion and related stance clips. Action-specific torso motion is preserved in the other full-body clips. The leg solver follows the original animated toe paths with per-foot constant vertical clearance offsets (32.71 mm left, 26.42 mm right) so the actual compiled boots clear the ground. Hip spacing and calf lengths come from the Persona. Two-link IK preserves contact trajectories instead of stretching a leg away from its goal. A reach-aware pelvis adjustment exists for extreme targets; authoring reports record whether it is needed.

Knee planes are transported from the Persona reference with the animated body rotation. Animal-rig knee-plane singularities caused flips in an early trial, so the final solver uses the Persona's preferred bend direction and stable anatomical roll frames. The native foot orientation changes still ride on the flattened reference stance. Root travel and foot-contact timing are retained; this is not a replacement gait loop or a time-compressed Dota run.

Head and left-hand world orientations are preserved from the original clips. Weapon/prop target positions follow their changed anatomical anchors while retaining their original orientations. During the raised-book idle and opening transition, a left-arm two-link solve keeps the book choreography relative to the visible head, accounting for the existing neck point constraints. This correction blends in with book opening and preserves the grip without moving the clavicle or stretching the arm. Other arm gestures retain their native action behavior. A separate compiled-skin comparison against the working Test.30 reading pose samples five open/held frames: maximum page-skin difference in head space is about 0.271 mm.

## Native event compatibility

The current game has clip events such as `CNmClipDocEvent_TaggedSound` that CSDK 13 cannot allocate. `compile_posture_v32.py` compiles pose-only sources and `native_clip_metadata_v32.py` grafts the new compressed pose bytes, pose offsets and track-compression settings into the original live-game clip container. Original events, root motion, sync, duration, float-channel and secondary-animation data are retained. All non-DATA blocks come from the original native resource.

The KV3 writer now supports binary blobs for the pose data. Layout follows the checked-in ValveResourceFormat serializer. Every graft is independently decoded by Source 2 Viewer and compared with the intended DATA, including exact pose-blob bytes and resource annotations. Sources with native event definitions remain under `assets/v32_reference/pose_sources`; the addon compiler input deliberately has its event tracks cleared because the native metadata is restored after compilation. Use the scripted pipeline rather than manually recompiling those inputs for packaging.

## Build and review

Isolated addon: `C:/dev/tools/Reduced_CSDK_13/{content,game}/citadel_addons/invoker_rem_book32`. Baseline: `staging/v31_compiled`. Plan: `config/runtime_v32_plan.json`. Final retarget settings and per-clip errors: `config/v32_posture.json`. Frozen source inventory: `config/v32_pose_source_inventory.json`.

1. Blender background: `scripts/measure_posture_v32.py` (original reference measurement).
2. `python scripts/survey_pose_sources_v32.py` (freeze current native and custom full-pose sources).
3. `python scripts/author_posture_v32.py`
4. `python scripts/compile_posture_v32.py`
5. `python scripts/stage_posture_v32.py`
6. `python scripts/export_posture_v32.py`
7. Blender background: `scripts/review_posture_v32.py`.
8. Blender background: `scripts/check_reading_preservation_v32.py -- --baseline`, then the same script without `--baseline`.
9. `python scripts/audit_posture_v32.py`
10. `python scripts/package_posture_v32.py`

`scripts/render_posture_before_v32.py` renders the baseline with the same camera for comparison. The pose reviewer reconstructs existing neck, claw and book constraints and bakes them into temporary imported actions before rendering; this prevents render reevaluation from resetting those controls.

The pose review samples 280 poses across 18 compiled actions, including running, shooting, melee, ability casting, ordinary jumping, the custom spin, dashing and reading. It checks stable Persona calf lengths, finite skin coordinates and the existing book opening/hold/carry controls. Standing boots clear the review ground by about 5 mm. The complete content audit checks all 107 native clip contracts and every changed resource. Leg rotation is compared with the original complete leg's angular-motion budget; individual hip/knee rotation is redistributed when limb proportions change, so identical per-bone angular speed is not assumed.

Outputs: `reports/v32_{pose_review,content_audit,package_audit}.json`, `v32_vpk_verify.log`; `assets/rigged/previews/v32_{before_side,stand_side,stand_front,run_04,run_12,reading,jump}.png`; `dist/young_invoker_rem_0.1.0-runtime-test.32-persona-posture.zip`.

Final payload: 2,273 resources, 107 changed/added full-body clips, 2,166 resources identical to Test.31. No render model, bind, geometry, graph, physics, material, voice, helper, orb, projectile, sound or gameplay-data resource changes.

Live Deadlock graph/IK blending and cloth simulation remain to be checked in game. No game installation, execution or publication was performed. Keep Test.31 as rollback. Next user check should cover foot contact, all-direction movement, crouch/jump transitions, the second-jump spin, melee/abilities and the raised-book idle.
