# Movement recovery candidate — 2026-11-05

User tested test.6: body shifts during movement but limbs remain in idle; jump/casting poses also fail. Treat test.6's previous claim of a complete movement fix as disproven by this live test.

Current candidate: `dist/young_invoker_rem_0.1.0-runtime-test.7.zip`. It is a diagnostic recovery build, not a confirmed runtime fix. No live installation, launch or publication was performed by the agent.

## Findings

- Confirmed the installed test.6 VPK is byte-identical to the delivered artifact. Manager logs show its three repairs are hero/helper camera interfaces and hero tagged-sound binding; they do not repair limb animation. Other enabled mods were recorded, but this alone does not establish a conflict.
- Compiled mesh weights include the expected upper/lower limbs, ankles and hands. A new check imports compiled geometry and compiled clips together, without using the authoring actions: run foot centroid excursions relative to pelvis are about 0.40 m on both sides; second-jump feet move 0.39/0.49 m, and cast hand movement is 0.65 m. This proves offline skin deformation, not in-game graph execution.
- Compared 34 current game graphs against compiled clones. Most unchanged graphs preserve node structure and settings; expected clip substitutions remain. Chain-lookat weights differ slightly (uniform rather than source weighting); this does not establish a locomotion cause and remains to address separately. Exact remaining live failure is not yet proven.
- The source decompiler omits `AttachmentCameraData`, `TaggedSoundSettings_t` and cloth-ground metadata even when present in compiled DATA. Merely re-decompiling the current model does not recover them.

## Changes

- Removed the unused hero-orb overlay and anchor follower from gameplay/UI. Orbs remain on summoned Lil Helper, with attached helper hidden for the empty claw.
- Suspended the global contextual facial state machine, including its continuously playing full-body idle clip. Facial tracks baked into each custom action remain. Separate contextual damage/casting expression overlays need reintroduction after movement is confirmed.
- Only masked dragon-guide and claw supplemental states remain. A dedicated `claw` clip has no facial channels. Dragon guide clips also have no facial channels, preventing prop layers from replacing action expressions.
- Preserved all 75 body-clip bindings, six run/seven ranged choices, the second-jump spin, stock melee, test.6 geometry, foot planting and tail dimensions/physics.
- Recovered current camera-list and tagged-sound blocks from compiled installed-game DATA. Preserved explicit `resource:` tagged-sound references. Added the helper-attached camera list as well. Compiled attachment offsets/rotations are compared with the installed game, accounting for equivalent quaternion signs.

`config/runtime_recovery.json` enables this mode. Source remains `assets/rigged/invoker_runtime_v6.blend`; no geometry edits in this turn. Do not rerun the tail/foot builder.

## Verification and repeat build

Run `scripts/compile_csdk13.ps1 -Runtime`, then `audit_runtime.py`, `audit_runtime_layers.py`, `audit_helper_models.py`, `audit_patch_interface_v7.py`, `audit_native_sources.py`, `audit_tail_skin.py`. Stage with `stage_compiled_candidate.py --runtime`, package with `package_dmm.py --compiled staging/runtime_compiled --version 0.1.0-runtime-test.7`, then verify the VPK through Source2Viewer. Inspect compiler logs: its process exit code alone is insufficient.

Reports: `v7_compiled_deformation.json`, `v7_layer_mask_audit.json`, `v7_patch_interface_audit.json`, `runtime_audit.json`, `runtime_candidate.json`, `runtime_test7_package_audit.json`, `runtime_test7_vpk_verify.log`.

The attempted local-layer wrapper is unsupported with the reconstructed source layout in this compiler (disconnected input). It is not shipped. Recovery uses the previously compiling state-machine layer schema and verifies each state's bone mask. Do not claim an explicit outer local-layer mask is in the package.

## Retest

Close Deadlock, disable all older Invoker builds and other Rem animation/model replacements, import test.7 and enable it. Restart into Rem Hero Sandbox. First observe idle → forward run → strafe → stop; confirm alternating knee/ankle motion. Then first/second jump, primary fire, casts and melee. Check camera/aim and footsteps. Report whether limb motion returns; if it does not, isolate the custom gameplay graph against a pure stock-animation binding next. Do not keep calling the skinning broken when compiled deformation already passes, or claim the manager's repair restores custom animation blending.

Reference: https://docs.deadlockmods.app/using-mod-manager/fixing-mods-after-updates and https://docs.deadlockmods.app/developer-docs/mod-compatibility . Live checks remain necessary.
