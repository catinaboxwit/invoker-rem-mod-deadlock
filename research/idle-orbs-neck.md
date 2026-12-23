# Idle claw arm, animated orbs and neck cap

Open `assets/rigged/invoker_rem_orbs.blend` and press Play. The default action is `Invoker_Idle_Claw_Orbs`, a 696 frame / 23.2 second review loop at 30 FPS. `assets/rigged/invoker_rem_orbs_idle.glb` includes the combined body, dragon and orb display as one animation, with embedded textures.

Review images:

```text
assets/rigged/previews/idle_claw_orbs.png
assets/rigged/previews/claw_orbs_closeup.png
```

## Right arm and hand

The reference is `idle_anim` from the installed young Invoker persona. Its right clavicle, upper arm, forearm, wrist and finger rotations were retargeted to Rem. That motion supplies the default idle and the armed baseline in the six Invoker runs and the saved Rem aim/run references. The seven ranged casting gestures and Rem's melee arm motion remain available as overrides. The left hand keeps the dragon carry pose.

## Neck

The vertical separation from `neck_0` to `head` was sampled across the persona idle. Its median is 0.22134 source Blender units. At the character fit scale of 0.44, the reference is **0.09739 meters**. Rem's original rest-pose separation is approximately 0.135 meters.

The new default idle and all 22 previously saved body clips have head translation tracks that cap this vertical separation at the scaled persona-idle value. Head rotations remain animated. Rem's original 283 bone bind skeleton is unchanged; this correction is in the prototype's animation tracks. The cap still needs to be carried into the compiled replacement clips used by the game.

## Candle replacement

The three original model files are:

```text
models/heroes/invoker_kid/invoker_kid_quas.vmdl_c
models/heroes/invoker_kid/invoker_kid_wex.vmdl_c
models/heroes/invoker_kid/invoker_kid_exort.vmdl_c
```

Each remains an attached seven-bone prop rig, parented through `Orb_Claw_Anchor` to Rem's `hand_R`. This preserves the original animated jaw and limb motion without adding bones to Rem's hero skeleton. The original candle mesh is retained only in the hidden Rem reference collection.

The occupied space was measured from Rem's original weapon mesh: approximately **0.298 × 0.372 × 0.261 meters**. Updated on 2026-11-04: the orb centers now form a row at the claw palm's height, with a 0.13 meter forward offset to clear the hand. Each orb's reference diameter is 0.065 meters, with a nominal gap of 0.012 meters and gentle 0.003 meter spacing movement. This replaces the circular orbit so all three can read clearly. The tighter cluster removes vertical bobbing; per-frame centering prevents source prop animations from pulling the balls out of their plane. Their base rotations and facial/limb motion remain active. Measured gaps and footprint samples are in `reports/orb_palm_layout.json`.

| Orb | Original clips |
| --- | --- |
| Quas | `invoker_quas_idle`, `spawn_orb_ice_loadout_idle` |
| Wex | `invoker_wex_idle`, `spawn_orb_electric_loadout_idle` |
| Exort | `invoker_exort_idle`, `spawn_orb_fire_loadout_idle` |

Each prop blends between its two clips. Playback is about 0.30 and 0.286 of the source speeds, adjusted to close the display loop. The source loadout clips move the models several meters around the original hero; those root translations are removed for the hand attachment. Their rotations and jaw/limb movement are retained. Gentle spacing movement is added around the hand anchor.

## Checks and remaining integration

`reports/idle_orbs_neck.json` records the source measurements, sizing, action updates and footprint samples. `reports/idle_orbs_validation.json` records 67 neck samples across the saved body actions, unchanged Rem bone hierarchy, normalized orb weights and a zero-distance orb loop closure. `reports/idle_orbs_glb_validation.json` confirms nine meshes, four skins (283/7/7/7 joints), embedded textures and one merged display animation.

The body action library remains available in the Blender file. The GLB is the combined idle display rather than an export of every action combination. In-game animated prop or particle attachments, muzzle/projectile alignment, animation-graph routing, compiled clips and VPK packaging remain pending. The dragon's flat-floor carry behavior and rigid cloth limitations from the previous prototype still apply.

To rebuild all stages from the exported assets:

```powershell
.\scripts\build.ps1 -IncludeOrbs
```
