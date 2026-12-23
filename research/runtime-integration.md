> Current dragon drag changes: [Tidehunter reference and rework](dragon-drag-rework.md). Earlier integration details follow.

> The sleeve/cape cloth, icons, materials and second-jump update supersedes the original integration details below. See [current upgrade notes](runtime-character-upgrade.md).

# Runtime integration checkpoint

Current build: `0.1.0-runtime-test.3`. Read `../dist/RUNTIME_TEST_README.md` before sandbox testing.

Authoring: `assets/rigged/invoker_runtime.blend`, derived from the facial authoring scene. Runtime orbs reuse 18 previously unweighted Rem balloon bones; no new model bones or rest-hierarchy changes. Orb deformation was compared with the original prop rigs over 25 sampled frames, with maximum error about 0.000002 m. Final gameplay/UI FollowBone maps balloon_attach to hand_R.

The rebuilt AG2 skeleton preserves all 128 original bone IDs, their order/parents and 49 low-LOD bones, and adds facial float channels and the orb mask. Thirty-four graph documents are cloned under animgraphs/invoker_rem, retaining stock game parameters and event structure. Seventy-four clip bindings route custom idle, six run choices, seven ranged choices and cast/knockdown clips. Selector Reset Time and Play Reverse inputs are forwarded to each child. Stock melee is unchanged. Contextual facial states overlay zero bone weight; orb motion overlays only its 18 bones.

The native mesh uses the closed-mouth shape as its basis, inverting neutral_closed to neutral_open. Fifty facial curves are exported into the 21 clips. CSDK accepts these channels; automatic application to runtime mesh morphs remains unverified. A survey found no float sets in 107 installed stock skeletons, so this needs direct client observation.

PhysicsJointConical entries restore 28 decompiler-dropped joints from the original PHYS resource. The conversion follows the reviewed source in https://github.com/Yelafree/DeadlockModBuilder (RagdollJoints/Program.cs). The compiled parent/child pairs, limits, collision flags and friction match the original; original cloth simulation was not reconstructed.

Only the SDK's game/citadel/gameinfo.gi gained read-only live-game search paths. Its pre-change copy is reports/csdk13_gameinfo_before_runtime.gi. Live game installation files are untouched.

## Rebuild from exported DMX sources

```powershell
powershell -ExecutionPolicy Bypass -File scripts/compile_csdk13.ps1 -Runtime
python scripts/audit_runtime.py
python scripts/stage_compiled_candidate.py --runtime
python scripts/package_dmm.py --compiled staging/runtime_compiled --version 0.1.0-runtime-test.1
& tools/cli/Source2Viewer-CLI.exe -i dist/young_invoker_rem_0.1.0-runtime-test.1.vpk --vpk_verify
```

To regenerate DMX, run export_native_sources.py on invoker_runtime.blend, export_runtime_actions.py --all on invoker_rem_faces.blend and --orbs-only on invoker_runtime.blend. Use the isolated tools/blender-profile configuration described in earlier notes. Exporter undo invalidates Blender object references; scripts reacquire them.

Evidence: reports/runtime_audit.json, runtime_candidate.json, runtime_*_compile.log, runtime_vpk_verify.log, config/runtime_bindings.json and config/runtime_orbs.json. The compiled mesh preview uses authored poses and emulates graph layering; it is not an engine test.

Remaining before a public release: sandbox validation, runtime facial morph binding if needed, global neck handling across stock poses, stock-pose orb clearance, material/eye assessment, muzzle/camera checks, dragon slope behavior and death/respawn. Projectile particles remain stock.

The compiled mesh roundtrip exposed an exporter recentering bug affecting parentless orb meshes. export_native_sources.py now bakes each runtime orb object transform into its vertices before export. render_runtime_review.py emulates the idle/orb layers and hand follow on the actual compiled mesh; orb bounding-box differences from the source authoring deformation are under 0.000003 m for all three props. See reports/runtime_compiled_orb_review.json and assets/rigged/previews/runtime_compiled_review.png. This is offline validation, not observed engine execution.
