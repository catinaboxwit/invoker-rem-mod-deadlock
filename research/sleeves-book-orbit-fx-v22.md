# Test.22 checkpoint — 2026-11-06

User reports test.21 looks good except recurring inward cuff rolling. They request actual held strap and two closure belts from Rem & Relaxation, dark brown on the tome. Follow-up requests real hand orb orbit, original idle animation test, removal of tiny blue candle flame, and original orb/dragon lighting and effects where compatible.

Final deliverable: `dist/young_invoker_rem_0.1.0-runtime-test.22-orbit-fx-book-straps.zip`. Complete package over test.21; do not layer older Rem/Invoker replacements. Test.21 remains rollback. No Steam installation, game testing or publication performed.

## Sleeve change

`compile_sleeves_straps_v22.py` replaces the four independent sleeve tube extrusions with two-column panels. Eight dynamic render controls derive X from their longitudinal neighbor and Y across the opening. Twenty-four explicit rods retain width, edges, diagonals and minimum root-to-tip span. Native output has 180 physics nodes and 43 rotation frames, without generated `$cciv_cloth_sleeve*` tube controls. Original source weights and geometry are unchanged.

Removing tube supports also removes their mass. Calibration sums the prior station's center/support masses and matches each new station's inverse mass. The compiler uses ClothChain joint mass paint; duplicate ClothNode mass does not override it. The response couples across joints, so a square-root correction converges while full-ratio corrections oscillate. Maximum final relative inverse-mass error is 0.00058234 (0.0583%). All other cloth masses, integrators and anchor classes compare equal by control name. CSDK normalizes frame axes; compare reference pairs unordered. Its explicit X0/Y0 origins resolve to the current node, so use valid three-point frames. Four sleeve-middle and five existing cape-tip frames use simplified single-polygon fitting; no unreliable-node-base warnings remain. Live stability is unverified.

## Actual reference straps

The original downloaded skin is cached as disabled `F:/SteamLibrary/steamapps/common/Deadlock/game/citadel/addons/686938_pak02_dir.vpk`; the user originally identified it as pak12, but that filename later contained a different active addon. Use cached native source `assets/v18_reference/rem_relaxation/source/familiar_wip_pillow4.dmx`.

`reports/v22_case_components.json` identifies welded connected components: 1 full held strap (1,690 triangles), 2/3 closure belts (810/802), 7/8 buckles (168 each), 11/12 pins (40 each). These replace test.18's partial 224-triangle grip snippet. Existing 192-vertex /112-triangle tome shell is preserved. Total 3,830 triangles. Native hand-contact weights and carry ancestry are retained. Closure belts project around the rectangular tome surface rather than into its thinner body. Both carried and detached sources are authored with the same canonical fit, original reference UVs and normal map. Dark brown linear leather tint [.085,.032,.012], roughness .78; dull brass hardware. Static compiled front/back renders were visually inspected.

## Animated orbs and elemental effects

The previous held orbs were snapshots weighted entirely to hand_R. Those three DmeDag meshes are removed from a new body source; original body, head, hair, cape and sleeve compiled primitives compare exactly, including indices and weights. The 398 original render bones, parent transforms, skin flags, gameplay graphs and sampling references are preserved; only expected hand/book influence spheres change.

`author_animated_orbs_v22.py` imports the original orb rigs and `invoker_quas_idle`, `invoker_wex_idle`, `invoker_exort_idle`. Root translation is stripped; original facial/bone animation remains. Each is uniformly fitted to 2.30 Source-unit maximum authoring extent, centered, and exported with an embedded looping `ACT_DOTA_IDLE` sequence. Compiled idles sampled via glTF show 160/185/200 frames and substantial mesh motion. Trailing static Wex frames are trimmed by the toolchain. Maximum compiled bounding radii: .032563/.030320/.036021 m. No hero graph or animation clip is replaced for these idles.

`prepare_orb_fx_v22.py` creates independent particle-model children. Each parent has one particle, a 4.8 cm radial offset phased 0/120/240, translation lock to CP0 and rotation at 60°/s about world Z. It publishes the moving particle position into child CP3. Child model and elemental effects follow CP3, so hero actions cannot cap or flatten their animation. A 4 cm conservative orb radius bounds all sampled compiled idles; the orbit's actual sampled pairwise sphere gap is .014555 m. A swept sphere around the shared center excludes 519 hand/finger bind vertices with .015383 m minimum gap. It moves the center farther out as needed; this is not a proof over every game animation.

The explicit `iv_orb_cluster22` attachment follows hand_R. Use the Valve `particle` / `particles_list` model hook with `attachment_point`, `attachment_type=point_follow` and zero offset. This makes the runtime attachment explicit rather than relying solely on a named particle preview configuration. The same standard hook attaches the dragon's namespaced ambient to helper `ability_apply`. Local schema: `C:/dev/tools/Reduced_CSDK_13/game/core/models_base.fgd`; Source2Viewer's `Renderer/Renderer/SceneNodes/ParticleSceneNode.cs` documents and implements this model attachment contract. Particle configurations remain for preview use. Stock candle/UI ambient and their eight leaf visuals are empty; stock helper ambient is also empty to avoid a second Rem effect instance. Native ability/projectile gameplay tracking is untouched.

Sixteen original Dota elemental particle resources are adapted: five Quas, five Wex including nested sparks, four Exort, and dragon fire/light. Sixteen textures are imported into namespaced paths. Legacy control points compile into modern transform inputs correctly. Sizes, velocities and depth bias scale to the small models. Light-flare light_glow_01 and particle_flare_004_mod are absent from installed resource inventories; available aircraft_blue and particle_flare_004b_mod are used. Dragon CreateOnModel uses render-bounds fallback; its missing Dota hands hitbox lock becomes CP0 following for the light particles. Existing compatible emissive/rim/scrolling detail materials are preserved byte-for-byte. Dota's full shader pipeline is not identical to Deadlock PBR/NPR.

Sources were extracted read-only from installed Dota/Deadlock VPKs into `assets/v22_fx_reference`. Source2Viewer's [format support documentation](https://s2v.app/ValveResourceFormat/guides/format-support) describes the reconstructed model/animation/cloth exports; compiled round trips remain the verification target.

## Build and verification

Plan: `config/runtime_v22_plan.json`; isolated content/game addon `invoker_rem_straps22`. This task writes only beneath C:/dev.

Build order from sources:

1. `prepare_sleeves_straps_v22.py`, `author_case_straps_v22.py`, `compile_sleeves_straps_v22.py`. The compiler saves fresh `assets/v22_reference/pre_fx_hero.vmdl` after cloth mass calibration.
2. Blender background/factory startup: `author_animated_orbs_v22.py`.
3. `prepare_orb_fx_v22.py`, `compile_orb_fx_v22.py`. Do not run the sleeve compiler afterward without reapplying FX.
4. `stage_sleeves_straps_v22.py`, `export_review_v22.py`.
5. Blender: `review_orbit_fx_v22.py`; optionally `render_book_straps_v22.py`.
6. `audit_sleeves_straps_v22.py`, `build_sleeves_straps_v22.py`.

Blender: `C:/Program Files/Blender Foundation/Blender 5.2/blender.exe`. Compiler: Reduced CSDK 13 `game/bin/win64/resourcecompiler.exe`. CLI: `tools/cli/Source2Viewer-CLI.exe`. Compiler exit 0 can hide errors; scripts require `0 failed` and inspect error text. Exporter undo invalidates Blender object/action handles; reacquire by saved names after each export. PowerShell executes the next statement after Python failure unless explicitly guarded.

Final expected payload: 2,155 resources; four existing resources changed, 61 added, 2,090 baseline resources unchanged. All 1,938 Persona-substituted Rem voice paths and 35 helper vocal effects compare byte-identically to test.21. Other unchanged animation/graph/material resources inherit their earlier audits. New/changed dependency closure checks both stock citadel/core inventories; default shader texture references remain stock and no default material assets are packed. Every packed entry, VPK hashes/CRCs and ZIP contents are verified.

Reports: `v22_content_audit.json`, `v22_orb_pose_review.json`, `v22_staging.json`, `v22_package_audit.json`, `v22_vpk_verify.log`. Orb preview frames 0/1.5/3/4.5 seconds render compiled model idles with reconstructed orbit mathematics, not native particles. Book previews inspect compiled prop geometry/materials. No offline Rubikon or native Deadlock particle simulation is claimed. Still test hand clearance during actions, particle light/visibility/cleanup, helper body fire placement, cuff stability and carry/throw in game.
