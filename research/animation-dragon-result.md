# Persona animation and dragon prototype

The Blender prototype is `assets/rigged/invoker_rem_dragon.blend`. It opens with `Invoker_Run_01` active and the timeline set to that loop. Press Play to inspect it. The other actions are in the Action Editor; their muted NLA tracks keep the thirteen new actions organized without combining their poses. Original Rem reference and melee actions remain available separately.

The portable static model is `assets/rigged/invoker_rem_dragon.glb`. The animation library export is `assets/rigged/invoker_rem_dragon_animated.glb`; it contains the thirteen new persona clips and nine retained Rem reference clips, including melee.

## Requested animation mapping

| Blender action | Dota source sequence | Intended use |
| --- | --- | --- |
| `Invoker_Run_01` | `run_anim` | Run variation 1 |
| `Invoker_Run_02` | `run_anim_var1` | Run variation 2 |
| `Invoker_Run_03` | `run_anim_var2` | Run variation 3 |
| `Invoker_Run_04` | `run_anim_var3` | Run variation 4 |
| `Invoker_Run_05` | `run_anim_var4` | Run variation 5 |
| `Invoker_Run_06` | `run_anim_var5` | Run variation 6 |
| `Invoker_Ranged_01` | `attack_anim` | Primary ranged gesture 1 |
| `Invoker_Ranged_02` | `attack1_cheeky` | Primary ranged gesture 2 |
| `Invoker_Ranged_03` | `attack2_anim` | Primary ranged gesture 3 / designated attack2 casting gesture |
| `Invoker_Ranged_04` | `attack3` | Primary ranged gesture 4 |
| `Invoker_Ranged_05` | `attack4_anim` | Primary ranged gesture 5 |
| `Invoker_Ranged_06` | `attack5_anim` | Primary ranged gesture 6 |
| `Invoker_Ranged_07` | `attack6` | Primary ranged gesture 7 |

The source sequences were exported from the installed young-persona model and baked at 30 FPS onto Rem's original rig. The torso and right arm follow Invoker's gestures. A Rem carry pose is retained on the left arm and fingers for the tail grip. Ranged actions contain upper-body tracks, so the eventual game graph can combine them with locomotion.

The six runs are style variants of forward locomotion. Directional strafing, backward movement, transitions, aiming and fire-rate timing still need animation-graph work. The seven gestures are animation assets at their original source durations; they have not been installed as per-shot replacements in Deadlock.

The original `melee_quick_1`, `melee_quick_2`, `melee_hit` and `melee_start` Rem clips are retained for melee. The dragon is driven through the pillow chain when those clips are previewed.

## Dragon pillow replacement

The source is `models/heroes/invoker_kid/invoker_kid_trainer_dragon.vmdl_c`. The 3,486 vertex mesh and its textures were exported to `assets/invoker_persona/dragon/`.

The tail tip is placed at Rem's `pillow_0` grip. The tail is rebound through `pillow_0`, `pillow_1`, `pillow_s_0` and `pillow_s_1`, with the body following the end of that chain. No bones were added to Rem's 283 bone skeleton. Dragon fingers, legs and face are currently a rigid part of the carried body.

The new run and ranged clips have a flat-floor carry adjustment baked into the pillow bones. The dragon stays near the floor while its tail follows the carrying hand; this is not a live collision or physics simulation. Slopes, steps, turns, transitions and the more extreme melee frames still need game testing and adjustment. The rest-pose mesh is oriented for the tail grip; the animated carry poses provide the intended drag motion.

Preview renders:

```text
assets/rigged/previews/dragon_rest.png
assets/rigged/previews/dragon_run_01.png
assets/rigged/previews/dragon_ranged_03.png
assets/rigged/previews/dragon_rem_melee.png
```

## Projectile visual

`attack2_anim` supplies the body and hand casting motion. Projectile appearance comes from a particle system. The local model sequences contain no separate sequence named `Attack2 projectile`.

A persona projectile candidate is `particles/units/heroes/hero_invoker_kid/invoker_kid_base_attack_all.vpcf_c`. Its decompiled source is saved as `assets/invoker_persona/projectile/invoker_kid_base_attack_all.vpcf`. It references child particle systems that still need extraction and adaptation for Deadlock; this file has not been installed as a projectile replacement.

The game hookup needs the projectile's visual origin aligned with the casting hand and the existing shot events. Deadlock animation clips also need their original gameplay events preserved when replacing their motion data. See the tool's [animation format support](https://s2v.app/ValveResourceFormat/guides/format-support).

## Validation and rebuild

`reports/animation_dragon_validation.json` records normalized skin weights on all six meshes, the unchanged 283 bone hierarchy, and 39 sampled frames across all thirteen new clips. All sampled geometry was finite. The dragon's lowest vertex in those samples was between 0.010 and 0.056 meters above the flat reference floor. These samples do not establish collision correctness throughout every clip or in game.

To rebuild from the source exports already in the workspace:

```powershell
.\scripts\build.ps1 -IncludeDragon
```

ModelDoc mesh-group setup (including the original `pillow` visibility group), material and particle conversion, clip compilation, animation-graph routing, addon packing, and in-game checks remain.
