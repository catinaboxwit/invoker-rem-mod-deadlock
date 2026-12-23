# Persona cape construction and transfer to Deadlock

Analysis date: November 14, 2026. This is a source/data investigation, not a new mod build or a native physics test. No game, manager, existing mod source, staging payload, distribution VPK or ZIP was changed.

## Finding

Most of the original cape's *mechanism* can plausibly be reconstructed in Deadlock. It is considerably more specific than five generic hanging chains: four shaped proxy strips drive ten cape bones; separate proxy structures drive the collar, rear bow and front tie. The important missing pieces are those structures, their original bone bindings and their different per-region settings, rather than an unavailable Dota-only self-collision switch.

The relevant original data is recoverable: **89 proxy points, 17 pinned and 72 simulated; 23 driven garment bones; 260 internal rod constraint records; 110 soft-offset records; and three torso capsule shapes.** These counts cover cape, collar, bow and tie, excluding sleeves, hair and orbs. They describe recoverable compiled data, not a percentage guarantee of matching runtime motion.

The safe transfer route is to reconstruct those structures, fit them and the visible garment to Rem in the same coordinate system, compile the result, and compare the emitted physics before native testing. Pasting Dota's PHYS bytes onto the current hero would leave bone indices, hashes, bind frames, offsets, distances and unrelated physics inconsistent.

## Sources read directly

Freshly extracted from `E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk`:

- `models/heroes/invoker_kid/invoker_kid.vmdl_c` — body skeleton and shared cloth physics; SHA 256 `403813a6d7b58701b95ad782530135a9c302172aa08ce909d1276c0d63e32532`.
- `invoker_kid_cape.vmdl_c`, `invoker_kid_shoulder.vmdl_c`, and `invoker_kid_sleeves.vmdl_c` in that same model folder — actual item meshes, UVs and skin weights.
- Original compiled cape material, `materials/models/heroes/invoker_kid/invoker_kid_cape.vmat_c`.

Fresh stock Deadlock comparison, extracted directly from `F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk`, bypassing mod overrides:

- `models/heroes_wip/familiar/familiar_wip.vmdl_c` — stock Rem, 283 bones, 146 cloth controls, 49 static.
- The alternate `familiar.vmdl_c` has no FeModel and is not the useful cloth reference here.
- Eight additional shipped models were checked for feature examples. In particular, the Warden resource has a fit matrix with ten fit weights, targeting `club_0`. This is evidence that the same multi-point fitting record type occurs in shipped Deadlock content; it is not a test of our reconstructed bow or tie.
- Current port comparisons use Builds 43 and 59. Build 59 remains the latest source candidate, not the currently enabled Build 43.

`reports/cape_transfer/source_inventory.json` records source paths, complete hashes, table counts and scalar settings. Raw decoded DATA/PHYS and the fresh item glTF exports are alongside it.

## How the visible garment is assembled

The main Persona body model contains the shared skeleton and FeModel. **The separate cape, shoulder and sleeve item models contain no FeModel.** Their skeleton bones are subsets of the body skeleton, allowing their skin weights to use the body's driven bones. Exporting just the cape item therefore does not export the thing that simulates it.

The visible cape item has **804 exported vertices and 1,024 triangles**, forming three connected garment pieces after coincident-position seam welding:

| Piece | Exported vertices / triangles | Main original bones | Construction |
| --- | --- | --- | --- |
| Central drape | 372 / 472 | `cape_tail_b_0/1_l/r` | One connected visible drape blended across left/right b controls and the torso at its attachment. |
| Outer tail on one side | 216 / 276 | `cape_tail_a_0/1/2_l` | Separate shaped panel with a shoulder attachment and graduated dynamic weighting. |
| Opposite outer tail | 216 / 276 | `cape_tail_a_0/1/2_r` | Mirrored counterpart. |

The shoulder item contains **2,056 exported vertices and 2,686 triangles**, with fourteen connected components at the investigation's 1 micrometre seam-weld tolerance. Its two large 499-vertex components include the shoulder/collar halves. Other components include rear bow/loops, two hanging rear ribbons, front tie-related pieces, and rigid torso/waist decorations. Those decorations are not all simulated just because they use the cape material.

The upper shoulder/collar geometry deliberately mixes torso, clavicle and deltoid support with the collar bones. The hanging rear ribbons use `bow_rear_0/1/2`, rather than being independent free capes. Front tie components blend `tie_0/1` with torso support. A chest decoration is entirely `spine_3`; several waist decorations use pelvis/spine bones and no cloth bones.

This distinction matters: restoring the entire shoulder item to loose cloth would change rigid decorations and accepted waist/belt behavior. A future port should restore only matching original garment regions and preserve the current separate belt and other accepted clothes.

![Original visible garment and proxy topology](../reports/cape_transfer/original_cape_parts_and_proxies.png)

The diagram shows original rest geometry and recovered proxy topology, not a settled in-game pose. Large Dota source dimensions are its original coordinate scale, not the fitted Rem dimensions.

## What actually drives each part

The body FeModel has 229 controls:182 generated proxy points, eleven initial skeletal anchors, and 36 position-driven output controls. Of the 182 proxy points,35 are pinned and 147 move; the other 36 controls after `m_nFirstPositionDrivenNode=193` are output bones, not 36 extra freely simulated cloth particles.

Cape-related groups are:

| Original proxy group | Pinned / moving points | Source faces | Rod records | Driven garment bones |
| --- | --- | --- | --- | --- |
| `m4`, cape | 8 / 28 | 14 quads | 90 | Ten `cape_tail_a_*` / `cape_tail_b_*` bones |
| `m5`, collar | 4 / 22 | 12 triangles + 8 quads | 88 | Eight `cape_collar_*` bones |
| `m0`, rear bow/ribbons | 2 / 10 | 5 quads | 33 | Three `bow_rear_*` bones |
| `m8`, front tie | 3 / 12 | 8 quads | 49 | Two `tie_*` bones |

The cape's 36-point group comprises **four disconnected strips**, with 10,8,8,10 points respectively. The two outer a structures each have a five-station, two-point-wide strip; the inner b structures each have four stations. The visible central drape blends across the two b structures. The collar group has two 13-point halves. The bow/ribbon structure is one connected 12-point strip, and the tie one connected 15-point patch.

The strips have width and multiple rod constraints, so they determine shape and orientation together. They are not simply centerline bones with distant rendered fabric hanging off them. Rods connect nodes within these structures; the inspected Dota data has no cross-group rods joining cape to collar or bow. Their coordination comes from common anchors, the geometry, skin weights, goals and body collision, not a universal inter-layer stitching system.

The original cape's a roots are parented to their respective clavicles; b roots are parented to `spine_3`. Collar, bow and tie roots also use `spine_3`. Shoulder movement is therefore intentional at the attachment. Removing all shoulder influence everywhere would not reproduce this design.

Most garment output bones obtain position and orientation from proxy points using reverse offsets and node bases. `bow_rear_1` and `tie_0` use multi-point fit matrices. For the selected 23 garment output bones,21 have point/basis bindings and two use fit matrices. The output bindings include local frame adjustments; keeping positions while dropping those adjustments can change rotations and visible fabric thickness/offset behavior.

## The region settings are intentionally different

These values are taken from moving original proxy points. They are **compiled integrator values**, not blindly interchangeable ModelDoc UI values. For reference, the observed base compiled gravity is 360.

| Region | Compiled gravity | Point damping | Force/vertex goal attraction |
| --- | --- | --- | --- |
| Main cape | +1080, equivalent to 3× the observed base | 3,6,12 across regions | 0.064 or 0.274625; force and vertex values equal |
| Collar | **-360**, upward rather than downward | Approximately 15.12–32.40 | Approximately 0.130324–0.512 |
| Rear bow/ribbons | +1440 | 3,9,15 | 0.003375–0.125 |
| Front tie | +1800 | Approximately 10.14 or 22.815 | Approximately 0.038614–0.439843 |

The collar's upward acceleration, strong damping and shaped constraints are a concrete anti-sag mechanism. Copying the hanging cape's gravity onto it changes the intended behavior. Similarly, the bow's supported strip and strongly dynamic ends do not have the same job as the collar.

The current port's authored collars use gravity 0.3 downward, goal strength 0.3 and simplified extruded chains; compiled proxy gravity is approximately+108. The original collar proxy uses-360. The current cape chains use goal strengths 0.32/0.20/0.12 down the chain, with force attractions 0.032768/0.008/0.001728, whereas the original cape proxy has 0.064/0.274625. The port's moving cage points inspected here have zero compiled point damping, while the original has a spatial damping gradient. Global drag and solver flags also matter, so zero point damping alone does not prove the port has no damping at all.

The original has no animation stray-radius table. The port introduces bounded stray radii around animated chain goals. Those limits are a valid supported technique, but they are an added constraint that can fight body collision when a goal lies inside or too near the shirt. They should not be mistaken for original Persona settings.

The original's upper mesh keeps anatomical support, but dynamic influence generally increases down the panels. In the lower third of the two outer panels, median cape-bone influence is approximately 96.86%; it reaches 100% at some vertices. That differs from the old port's 85% synthetic-cloth ceiling, which leaves at least 15% anatomical influence through much of the hanging cloth. Build 59 removes that old ceiling on released long-panel regions, but also replaces the original distribution and geometry with its own fit. The best reconstruction should recover the original graduated distribution, rather than applying either one fixed blend or 100% cloth everywhere.

Absolute inverse masses depend on topology and the compiler's mass/area treatment. Preserve the original *relative* distribution and verify emitted values; do not transfer all raw masses without considering the fitted size. Changes in scale, limb proportions, motion speed and acceleration also prevent identical numeric settings from guaranteeing identical motion.

## Collision and overlap: what the original does and does not do

The Persona uses three torso cloth capsules attached to `spine_2`, `spine_1` and `spine_0`. They have native source-unit radii 6.7,8.2 and 11.2, with distinct positions and transverse extents. They use mask 15 and no selective vertex-map restriction. There are no separate cape-versus-collar collision shapes, self-collision layer records, anti-tunnel probes or world-collision node records in this inspected model.

The original therefore reduces overlap through its authored shape, anchored strips, region goals/damping, output bindings, graduated skin weights and coarse torso guards. It does **not** contain a magic no-overlap flag, a full rendered-shirt collision mesh, or a guarantee that Dota never clips.

The three source torso capsules can be used as a design reference, but must be fitted to the current shirt/torso, transformed with the garment, and assigned to the intended current collision layers. Copying mask 15 over the port's reserved masks could change other garments. Simply applying the initial global scale 0.44 is insufficient because the existing port uses anatomical frame fitting with different longitudinal proportions.

There is also **no original cape ground-collision configuration to transfer**: the inspected Dota FeModel's `m_WorldCollisionNodes` is empty. Stock Rem has world-collision flags on six tail nodes, but flags alone do not establish terrain contact. The installed Valve ModelDoc help distinguishes Dota heightmap ground support from Citadel's lack of that ground implementation. That help is evidence about the installed toolchain, not proof of every current engine behavior. Floor dragging remains a separate native test and design requirement. [Valve's distributed ModelDoc help, mirrored here](https://github.com/SteamTracking/GameTracking-CS2/blob/master/game/core/pak01_dir/resource/toolhelp_modeldoc_editor_english.txt).

### Correction to the previous investigation

Empty runtime `m_Tris`/`m_Quads` arrays do **not** mean no cloth proxy topology was authored. The source topology survives separately in `m_SourceElems`, while the solver uses rod constraints. Original Dota has 13 source triangles and 79 source quads across its whole FeModel. Stock Rem has 84 source quads. Build 43 has 24 source springs,6 source triangles and 90 source quads, largely generated chain cages; Build 59 has 24 springs,6 triangles and 81 quads.

The earlier finding of zero explicit self-collision layers remains correct, but it is also true of the original Persona and the checked Rem/Warden/Pocket resources. It should not be presented as the distinguishing reason this port fails. The more useful distinction is **original surface-shaped proxy strips and soft bindings versus synthetic narrow chain cages and altered skin/output settings**.

## What Deadlock already supports

| Mechanism | Evidence | Transfer assessment |
| --- | --- | --- |
| Proxy sheets with pinned/moving points and rods | Stock Rem:110 generated proxy points,84 source quads; current port also compiles cloth cages. | Core architecture can be rebuilt. Retarget topology/positions and recompile. |
| Blended proxy-to-skeleton offsets | Stock Rem has 325 `m_CtrlSoftOffsets`; Persona 222; current port 0. | Strong supported basis for restoring the missing blended attachment network. These are physics bindings, distinct from mesh skin weights. |
| Node-base orientations and reverse offsets | Present in stock Rem, current port and several other shipped models. | Preserve the original relationships; regenerate indices and coordinate-dependent values. |
| Multi-point fitting | Shipped Warden has one fit matrix and ten fit weights; Persona bow/tie use this feature. | Same representation exists in Deadlock. Reconstructed bow/tie need compiler and native verification. |
| Per-region goals, gravity, damping and relative mass | FeModel per-node fields and ModelDoc parameters; current port already uses varying gravity and goals. | Recoverable as a starting map. Recompile and tune for Rem's size and movements. Negative gravity is documented by ModelDoc, though not exercised by the eight additional examples checked here. |
| Torso capsules and collision masks | Both games and the port use them. | Refit shape/extent and isolate the intended garments. |
| Source geometry, UVs and original bone weights | Present in original cape/shoulder exports. | Can preserve detail while adapting binds and restoring only the appropriate garment regions. |
| Dota-specific material features | Dota cape uses `hero.vfx`; port uses `pbr.vfx` with NPR/status effects. | Existing texture/material adaptation remains necessary. Shader parameters do not provide cloth collision. Neither inspected cape material declares a backface-rendering flag. |
| Exact original motion under all gameplay conditions | Requires Dota animation goals, body proportions and runtime behavior as well as cloth data. | Cannot promise. Deadlock running, crouching, jumping and turning require native testing. |
| Guaranteed fabric self-collision or terrain dragging | Not configured on the original model; no native test performed. | No original implementation to copy or guarantee. |

There is no observed missing representation that forces the **main cape/collar/bow/tie** to remain generic chains. This is a strong feasibility finding, not proof that the existing compiler will reproduce every recovered record unchanged on the first attempt.

## Where the current port differs

The main cape's ten original `cape_tail_*` render bones are absent from Build 59. Its eight original collar bones, three bow bones and two tie bones exist with the `iv_cloth_dota_` prefix: thirteen of the 23 named output counterparts. Their existence does not restore the original 89-point proxy network.

The synthetic main cape uses five four-station chains extruded into triangular cages. That is sixty generated cage points, plus its twenty render/control bones, instead of the original 36 surface-shaped points and ten cape outputs. A higher node count is not a substitute for placing the proxy and its bindings on the intended cloth.

Build 59 already corrects the Build 58 axis error and removes long-panel arm weights. It also adds up to 18 cm of backward mesh displacement and uses two outer synthetic rails for the long panels, while the other rails retain their older layout. It is a different cape construction; more edits to those rails will not automatically reproduce Dota's four strips or ten output bones.

## Tooling issue discovered during this analysis

The current project executable reports Source 2 Viewer CLI **20.1.7467+9 e 2 e 6 c 7 f 67 e 3 c 4 e 5 a 5 f 443 a 60 c 3 a 5 d 841 ba 8 f 304**. Its fresh `.vmdl` decompiles of the original Persona and stock Rem contain no `ClothProxyMeshFile`, `ClothChain` or `ClothParams` authoring nodes, despite their compiled PHYS containing substantial cloth. Those exported model documents must not be treated as complete physics source or recompiled as faithful original cloth.

The raw PHYS dumps preserve the data used here. The local ValveResourceFormat source tree contains newer cloth reconstruction code, and the current upstream documentation describes cloth reconstruction as experimental. A newer cloth-aware tool is a promising source-recovery route, but its outputs still require comparison with the captured original tables. [Source 2 Viewer format and export fidelity](https://s2v.app/ValveResourceFormat/guides/format-support.html#models-vmdl).

glTF previews do not run the native cloth solver. The diagram and exported OBJ cages in this investigation are geometric references, not proof of native collision stability. The same [upstream documentation](https://s2v.app/ValveResourceFormat/guides/format-support.html#gltf-export) explicitly lists cloth simulation as absent from glTF export.

## Recommended implementation direction

1. Use Build 59's accepted non-cape features as the retained payload, but create isolated cape authoring sources. Preserve current sleeve, belt, body, book, orb, animation-graph and metadata behavior unless a specific shared dependency requires a reviewed adjustment.
2. Recover cloth-aware source from the original body FeModel, using the captured data as the authority. Start with the main cape's 36-point/four-strip network and ten original output bones; append the fitted render bones without disturbing the animation sampling prefix. Do not put two independent simulations on the same vertices.
3. Restore original cape weights by reviewed source correspondence. Fit proxy points, output bind frames, visible garment geometry and body capsules together. Preserve the intended clavicle/spine attachment distinctions and graduated release into cloth.
4. Compile and compare node counts/roles, topology, rod distances, output bindings, goal/damping/gravity maps, masks and dependencies. Check the emitted records rather than assuming authored settings survived.
5. Validate main cape motion in Deadlock before adding original collar/bow/tie structures. Then restore those modules with their own regional behavior, including collar uplift. Their original disconnected proxy groups allow a staged restoration, with shared anchors and skinning accounted for.
6. Use controlled native idle/turn/backward-run/crouch/cast/jump tests. Keep the performance preset fixed or disabled during comparisons. Evaluate floor behavior separately from torso and layer contacts. Neither a static export nor a lower raw-FK contact count establishes stable cloth.

This proposes a reconstruction of the original design, rather than another outward mesh offset. No new candidate package was compiled or installed as part of this analysis.

## Deliverables

- `reports/cape_transfer/original_cape_parts_and_proxies.png` — visually inspected part/proxy diagram.
- `reports/cape_transfer/transfer_blueprint.json` — reference mapping for all 23 garment outputs,89 proxy nodes,260 rods,110 soft offsets,21 node bases/reverse offsets and two fit-matrix outputs. Original source indices are retained; **not a ready-to-compile document**.
- `reports/cape_transfer/proxy4.obj`, `proxy5.obj`, `proxy0.obj`, `proxy8.obj` — recovered geometry-only proxy references in metres, X lateral / Y backward / Z up.
- `reports/cape_transfer/cape_structure_analysis.json` — complete component membership, skin influence totals, proxy roles, regional settings and current source-chain comparison.
- `reports/cape_transfer/source_inventory.json`, `native_feature_examples.json`, `material_comparison.json`, raw DATA/PHYS and fresh item glTF exports — underlying evidence.
- `reports/cape_transfer/validation.json` — all 28 integrity/consistency checks passed, including fresh source-byte comparisons, normalized finite skin data, recovered counts and the observed decompiler omission. The diagram was visually inspected. Native cloth execution remains untested.
- Investigation scripts: `inspect_cape_transfer_sources.py`, `analyze_cape_transfer.py`, `draw_cape_transfer.py`. They write evidence to the project and do not install or build a mod.
