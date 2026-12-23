# Cape investigation — November 14, 2026

The old packages have not picked up later cape edits. The enabled installed VPK is exactly Build 43. The user's subsequent discovery of backside clipping in pre-Build44 screenshots agrees with the package evidence: there was an older clipping problem, followed by additional regressions from later repair attempts.

Follow-up: the [original Persona/Deadlock transfer investigation](persona-cape-transfer-analysis-20261114.md) establishes that the original Persona also has zero explicit self-collision layers, and that authored cloth proxy topology is stored in `m_SourceElems` even when runtime triangle/quad solve tables are empty. Absence of self-collision is not the distinguishing diagnosis; original surface-shaped proxy strips and their soft bindings differ substantially from the port's chain cages.

This investigation changed no models, build outputs, game files, manager configuration, or enabled mods. New files are limited to investigation scripts and evidence under `reports/cape_investigation` and this report. Native game cloth was not executed or validated here.

## Installation and ZIP evidence

Inspected all 17 distribution VPKs from Build 43 through 59, their 33 private/site ZIPs, and their staged payloads. Every ZIP passed CRC checking; each contains exactly the matching distribution VPK. Every packed resource matches the corresponding staged resource. No VPK refers to an external archive chunk.

`dist` holds the development VPKs, one-VPK import ZIPs, manifests and guides. `dist/mod-site` holds ZIPs with friendlier VPK names plus a README for distribution. For the same build, the VPK content is identical. These are two wrappers for the same mod, not independent runtime versions.

At inspection, `F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\addons\pak01_dir.vpk` belongs to enabled local entry `local-a5df85c6-917a-40b9-861e-ce2c841b73ee`. Its complete SHA256 is:

`91e39f9186c78ac6bf4113cb2633113551320d31e42548721cca5bed883cf70b`

This equals the development Build43 VPK, its ZIP's VPK, and the historical Build43 checksum recorded in the project. Its embedded hero also matches Build43 exactly. The disabled older local Build43 and site Build44 copies likewise match their original packages. The manager log records copying and enabling these packages in sequence; it does not show recompiling them from the project.

The manager's higher-priority repair overlay contains four models for Bebop, Hornet/Vindicta, Shiv and Viscous. None overlaps the Invoker package. No other manager-enabled VPK directly overlaps the 2,290 Build43 resource paths. No relevant loose Familiar/Invoker files were found in the checked game model directories.

Two shared default material-mask texture dependencies are overridden by the enabled Bebop variants and differ from stock. These are textures, not cape meshes, skin weights or physics. This is a possible appearance interaction, not evidence of the cape being physically pulled into the torso.

## What can change outside a ZIP

These packages do use normal stock game dependencies. Builds43/44 have 33 direct dependencies outside the package; Build59 has 31. All resolve in the current stock Citadel/Core VPKs. They include stock hero graphs, skeleton/animation resources and default textures. A game update or global runtime settings can therefore affect an old mod's behavior.

However, there are no absolute/workspace/parent-traversal paths in the checked runtime resource references, and the live game search paths do not mount `C:\dev`. The custom cape vertices, weights and native physics reside inside the hero resource in the VPK. SDK paths in authoring plans and compiler provenance are not runtime links back to editable DMX files. Importing these ZIPs does not run the project's Python authoring scripts.

The byte comparisons rule out this installed Build43 being contaminated by Build59 model data. They do not independently verify every byte of the Steam installation against Valve's distribution manifests, or determine what a still-running game previously cached.

## Correct build history

| Comparison | Actual packed changes |
| --- | --- |
| 43 → 44 | Hero DATA block only; reading-book metadata. Every mesh block and PHYS block remains exact. Parsed DATA is identical after excluding `m_keyValueText`. |
| 44 → 45 | Dragon helper animation graph only. Entire hero resource identical. |
| 45 → 46 | Hero clothing skinning changes. Entire PHYS block still identical. |
| 55 → 56 | Hero and morph texture; selective old cape restoration. |
| 56 → 57 | Hero only; rear-shirt changes. |
| 57 → 58 → 59 | Hero and morph texture at each step; cape edits. |

The clothing overhaul starts at **46**, not 45. Reverting to 43/44/45 restores the older cape's problems as well as its older behavior.

## Concrete rig defects and limitations

### 1. The old control rails already zigzag inward

In the Build43/44 source, native chain0 backward coordinates are approximately **15.47, 38.31, 14.47, 43.54 cm**, at heights **77, 63, 49, 35 cm**. These are native model coordinates, not measured distances from the shirt. The third control reverses inward by approximately 24 cm before the last control reverses outward again. Other chains also alternate depth.

These controls were originally generated by sampling nearby cape vertices at height stations in `scripts/upgrade_runtime_character.py`. This is an approximate chain rig, not a simulation of the visible fabric surface. The original cloth settings retain animation goals and bend constraints around these rails.

![Authored cape control rails](../reports/cape_investigation/cape_control_rails.png)

The diagram proves the alternating control layout. Skin offsets and the solver mean it is not a literal outline of the rendered cape or proof that every simulated pose must assume that exact shape.

### 2. The older long cape mixes cloth and skeletal influences

Among 432 source positions in the two long panels, all432 retain spine weights in Build43/44, and292 also retain upper-arm or clavicle weights. Non-chain influence has a median of15%; the upper attachment region includes vertices with100% skeletal influence. The original authoring code deliberately capped added cloth influence at85%, leaving part of the old anatomical weights throughout the lower cloth.

This permits the skeleton and simulated controls to move the same fabric in different directions. It also means a collider acting on a cloth control cannot fully determine the skinned vertex's final location. Arm weights can be small at some vertices; the count alone is not a measure of visual severity.

Build46 retains the same old rails and PHYS, while changing upper garment skinning. Build56 restores the old long-panel weights. Build59 removes upper-arm/clavicle influences from all432 long-panel positions and releases the lower panel fully to its selected cloth chains, retaining a spine attachment transition at the top. Thus the old mixed weighting is not an unresolved diagnosis of Build59's entire long panel.

### 3. The old torso capsule is inside the rendered back

The old `spine_0` cloth capsule radius is **11.5 cm**. A narrow, central rear-shirt sample in the compiled Build44 standing pose has18 eligible vertices along that capsule's finite axis, with median radial distance **14.20 cm** and p90 **15.43 cm**. All18 exceed its radius by more than8 mm. A cloth control can therefore be outside that capsule while fabric still intersects the visible shirt.

Build59 increases the cape-only capsule to19 cm. The same narrow diagnostic sample is enclosed in the inspected standing/running/casting snapshots. This is a small proxy-fit check, not proof the whole animated shirt is covered or that19 cm is optimal. Increasing a capsule indefinitely can create unwanted separation and other cloth behavior.

### 4. There is no authored cloth surface self-collision here

Fresh PHYS reads for Builds43,44,46,56,58,59 show zero `m_SelfCollisionLayers`, and zero runtime triangle/quad entries in `m_Tris`, `m_Quads`, `m_SimdTris`, `m_SimdQuads`. This does not mean there is no authored proxy topology: `m_SourceElems` retains triangles/quads, largely extruded chain cages in this port, and the solver uses rod constraints. The original Persona also has empty runtime triangle/quad tables and no explicit self-collision layers, but has shaped proxy sheets with different bindings. The visible shirt and cape triangles are not automatically native cloth collision surfaces.

A body guard or corrected normals alone cannot guarantee that overlapping cape layers/ribbons stay apart. The original also coordinates these garments without explicit self-collision. These counts establish what is configured; they do not establish every internal behavior of the game solver or isolate the port's failure by themselves.

### 5. Later repair attempts introduced separate problems

Build49 added a per-point surface rig with a root-oriented frame; Build51 added upper-panel parent goals. Build56 removed those later frames/controls and restored the old cape. The old problem therefore predates that split-frame system.

Build58's authoring code changes source mesh X as if it were backward depth and selects lateral chains using source mesh Y. Its actual source-to-native conversion maps native X=-meshY and native Y=meshX. That edit moved the mesh sideways and selected the wrong lateral supports. Build59 corrects the frame and removes long-panel arm weights, but also moves visible cape geometry backward by up to18 cm. It remains an experimental redesign, not a demonstrated native-physics fix. Three inner control rails still retain their older layout, although the two long panels now use the outer rails.

## Global performance configuration is another test variable

The manager records **OptiLock FPS (Recommended)** applied on November12 at08:50 Pacific. The current gameinfo adds `cloth_sim_on_tick=0`, `presettle_cloth_iterations=0`, six `pred_cloth_*` values at0, threaded cloth/bone update settings, and `enable_boneflex=false`. Those added values are absent from the checked `gameinfo.gi.bak`; `cloth_filter_transform_stateless=0` occurs in both.

The mod ZIPs contain no such configuration override. Changing mod builds leaves this preset in place. Its presence is verified; its effect on this cape's jitter is **not**. The available file inspection does not establish the live value or support status of every convar. A controlled game test with the preset removed through DMM, using the same mod build and a full game restart, would separate this variable without inventing default values.

## Recommended next correction

Keep other accepted features fixed and use a cape-only branch. Before adding more mesh offsets, test the same cape with and without the global performance preset. Then isolate cloth-control placement, proxy fit, and skeletal-weight release one change at a time. Fit controls/proxies to the visible animated garment in the correct coordinate frame; preserve a controlled shoulder attachment while freeing the long hanging panels. Explicitly design layer separation instead of assuming the renderer's triangles participate in self-collision.

Build59 already addresses some earlier defects, so blindly applying those corrections again would repeat work. Native tests must cover idle settling, backward/diagonal movement, rapid turns, casting/melee and cape-layer contact. Offline FK contact totals, file parse success and static pictures cannot validate squirming or native solver stability. No new candidate build was produced by this investigation.

## Evidence and reproduction

- `reports/cape_investigation/installation_and_packages.json`: VPK/ZIP/staging hashes, ordered hero-block hashes, resource changes, installed entries and dependency resolution.
- `reports/cape_investigation/rig_and_environment.json`: source weights/control positions, freshly decoded packed PHYS/DATA, global settings and overlay inventory.
- `reports/cape_investigation/proxy_measurements.json`: bounded central-shirt/capsule measurements and selection definition.
- `reports/cape_investigation/shared_texture_comparison.json`: shared material texture overrides versus current stock.
- `reports/cape_investigation/cape_control_rails.png`: side-view control diagram.

From the project root, run `python scripts/investigate_cape_installation.py`, then `python scripts/investigate_cape_rig.py`, then `python scripts/illustrate_cape_investigation.py`. These inspect existing files and write investigation evidence only. The second script uses the existing local Source2Viewer CLI; all scripts use the current installed game and preserved source plans, so future environment changes can change the results.
