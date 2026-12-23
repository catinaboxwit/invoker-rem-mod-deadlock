# DMM 2.3.0 release readiness — 2026-11-04

Current status: **CSDK 13 compilation succeeded; a private body compile-test VPK/ZIP exists; full runtime integration is incomplete.** No upload or installation has occurred.

## CSDK 13 build result

User installed `C:\dev\tools\Reduced_CSDK_13` and created `invoker_rem`. Its regular `game/bin/win64/resourcecompiler.exe` compiled the model, nine initial PBR materials and generated textures. It also compiled a stock skeleton/clip compatibility probe (`.vnmskel` and `.vnmclip`) in an isolated `compiler_probe` namespace. **The missing compiler blocker is resolved, and separate CSWin64 is not required for these tested steps.**

The model build preserves Rem's gameplay graph, UI graph and skeleton references. Native material duplication was fixed, and both physics-hull DMX dependencies were supplied. The compiler sometimes returns process exit code zero on resource failure; `compile_csdk13.ps1` checks diagnostic errors too. Source-only native facial conversion bakes the requested closed-mouth base and remaps `neutral_open = 1 - neutral_closed`, preserving the original authoring scene and morph range.

Private artifacts: `dist/young_invoker_rem_0.0.1-compile-test.vpk` and adjacent ZIP. These contain 26 resources. Dependency closure was inspected: seven stock references exist in the live Deadlock VPK and zero references are missing. VPK hashes and CRC checks pass (`reports/compile_test_vpk_verify.log`). SDK-only compiler probes and the original skeleton copy are excluded from the package.

**This is a body compile test, not the full requested skin.** Orbs are not attached; custom body/claw/neck/facial tracks are not wired into the live stock graph. Ragdoll and in-game behavior remain untested. `assets/rigged/previews/compiled_body_review.png` renders the actual compiled mesh/materials with the saved idle action applied in Blender; it does not prove game animation behavior. See `dist/COMPILE_TEST_README.md` and `reports/compiled_candidate.json` for the exact limitations.

Repeat the compile with `scripts/compile_csdk13.ps1`, inspect/stage with `python scripts/stage_compiled_candidate.py`, then pack with `python scripts/package_dmm.py --version 0.0.1-compile-test`. The initial CSDK 12/CSWin64 prerequisite discussion below is historical research and is superseded by this tested CSDK 13 result.

## What passed

- Saved Blender skeleton: 283 original Rem bones, unchanged hierarchy and rest positions.
- Facial/body validation: 40 controllers, 50 driven morphs, 26 body profiles, closed idle/blinks, event priority/recovery and neck cap.
- Hand clearance: swept bounds of 534 hand/boundary vertices across 27 actions and 2,520 body frames, independently compared against all 697 orb frames. The anchor moved forward by another 0.073743 meters in the final facial scene, leaving a conservative separating-plane gap of 0.015 meters. This proves separation for the sampled authored poses, including arbitrary combinations of those sampled hand and orb poses; game interpolation/retargeting still needs checking.
- Native DMX body export: six meshes on 283 bones; separate orb sources each retain seven bones. Source world axes and scale were corrected and compared against the original Rem DMX. Joint local-position error is about 0.0000702 Source units and local-rotation error about 0.0000233 radians. VRF's `$cloth_`/`_cloth_` source naming is accounted for.

## Prepared handoff

- `staging/content/models/invoker_rem/invoker_rem_body.dmx` — persona body, clothing, hair and dragon.
- Adjacent `orb_quas.dmx`, `orb_wex.dmx`, `orb_exort.dmx` — separate props in attachment space.
- `staging/content/materials/models/invoker_rem/textures/` — extracted texture inputs.
- `staging/native_source_manifest.json` — mesh, armature and material-to-texture mapping.
- `staging/content/models/heroes_wip/familiar/familiar_wip.vmdl` — **uncompiled candidate** based on the installed Rem ModelDoc. Keeps skeleton, 50 attachments, graph references, game/camera data, hitboxes and primitive physics. Removes original render meshes, alternate bodygroups and LOD mesh references. Seven available original animation DMX dependencies are copied beside it. This candidate does not yet implement the extra orb attachments, custom graphs or materials.
- `staging/modeldoc_candidate.json`, `reports/native_skeleton_audit.json`, `reports/orb_palm_layout.json` — provenance and checks.

Native export uses the project-local [Blender Source 2 Tools](https://github.com/FellOffFuji/BlenderSource2Tools) fork. It runs only in a temporary Blender process and does not save exporter edits over the authoring scene. Scripts: `export_native_sources.py`, `audit_native_sources.py`, `prepare_modeldoc.py`.

## Compiler prerequisite

Update after user identified [CSDK 13](https://deadlockmodding.pages.dev/modding-tools/csdk-13): its guide, dated Nov 04 2026, describes a Dota Workshop Tools based kit with model editing, compilation and VPK creation. **Reduced CSDK 13 is the next toolchain to try**, rather than requiring a separate CSWin64 installation up front. Its page does not explicitly establish support for this model's AG2 references/custom graph changes; verify those during the first compile. Source 2 Viewer CLI is already installed locally. The CSWin64/CSDK 12 workflow below remains the researched fallback, not a confirmed requirement with CSDK 13.

The inspected E:/F: Steam libraries contain Dota and Deadlock but no CS2 tools installation. Their `game/bin/win64` folders contain compiler DLLs, without `resourcecompiler.exe`. No compatible compiler toolchain has been located in the checked project, Steam common folders or matching Downloads/Desktop folders.

The [Deadlock VMDL Compiler](https://github.com/kwlnd/deadlock-vmdl-compiler) requires a CSWin64 installation containing `game/bin/win64/resourcecompiler.exe`, plus a CSDK addon workspace. Its author documents compilation with AnimGraph 2 skeleton and graph references. Obtain/configure that toolchain before compiling this candidate. The Blender/GLB exports cannot be renamed into compiled `.vmdl_c` resources.

## Before a private game test

1. Author and compile materials/texture resources for the staged DMX material names. Fix the white eye shader and confirm normals, alpha and masks.
2. Implement the three orb model attachments and local animations at the verified anchor transform. Keep the 283-bone body skeleton compatible with Rem; separate props must not add unexpected hero bones.
3. Compile custom body clips, idle neck cap and facial controller/morph rules. Wire run/ranged variants, retained Rem melee, ability casts and health-damage events into the live graph. The JSON manifest and Blender NLA helper are authoring references, not executable game events. Stock graph references alone do not activate these features.
4. Check physics joints against the original compiled model; a decompiled ModelDoc can lose joint data. Retain current camera/healthbar/hero attachments and correct muzzle/projectile alignment.
5. Compile the model with the correct AG2 references, inspect its dependencies, and place only needed compiled overrides under `staging/compiled/`. Do not bundle the whole base game or original unmodified graph libraries.
6. Pack a private candidate with `python scripts/package_dmm.py`. This produces a single VPK plus a ZIP containing that VPK, without installing or uploading. Run Source 2 Viewer CLI `--vpk_verify` and inspect the model/resource references before importing.

## DMM import and publishing

[DMM's official library guide](https://docs.deadlockmods.app/using-mod-manager/library) accepts local `.vpk`, `.zip`, `.rar` and `.7z` inputs, with only a name required for local metadata. Use **Mods Library → Add Local Mod** for a private candidate and assign Rem as the hero/category. DMM import acceptance does not certify model compatibility. Local imports do not receive GameBanana updates. Version target verified against the [official v2.3.0 release](https://github.com/deadlock-mod-manager/deadlock-mod-manager/releases/tag/v2.3.0).

The normal public catalog/distribution route uses GameBanana. A DMM local import or shared profile is not a public upload of the VPK. Before a public soft release, establish:

- Passing sandbox tests: load/select Rem, run in all directions, ranged repeat fire, melee, all abilities, damage/recovery, death/ragdoll, respawn, shop/hero selection, camera, zipline and attachments. Check the orbs against fingers during transitions and confirm the anchor keeps its margin after game retargeting. Check dragon drag on slopes and clipping against the body/ground; the current floor behavior is baked.
- Actual in-game screenshots/video and an accurate alpha feature/limitation list. Current Blender renders may be labeled authoring previews but must not imply game-tested behavior.
- Release title/version, publisher handle and correct Rem skin/model-port category, install/uninstall steps, known conflicts with other Rem replacements, dependencies and tested game build. Installed `steam.inf` reports ClientVersion 6844, SourceRevision 11201066, VersionDate Nov 03 2026; the future test build must be recorded separately.
- Proper credits for Valve's original Dota/Deadlock models, textures and animations; credit only the adaptation work as new. Verify the applicable porting permissions/conditions for these specific assets before public distribution. GameBanana's [porting guidelines](https://gamebanana.com/wikis/755) list conditions and a takedown process; listing an owner is not proof of permission. Its [submission guidance](https://gamebanana.com/wikis/2014) requires credits in the Credits module and representative preview media. This remains a publishing prerequisite, not a statement that asset rights have been established.
- Public alpha should be a real working download; use a clearly labeled WIP presentation if only authoring progress is ready. The [WIP rules](https://gamebanana.com/wikis/1244) distinguish work in progress from a finished download release.

No public posting should be performed until the actual compiled candidate and its test results are reviewable.
