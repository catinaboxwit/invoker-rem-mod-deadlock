# ALL-element projectile / sustained-fire cleanup — Test.38, 2026-11-07

User reports that, after sustained ranged fire, projectiles visually stop traveling and show hit effects near their generated center/hand, while damage still works. Requests actual Persona combined-element projectile colors/effects and 40% smaller enemy-hit effects. This build is cumulative on Test.37. The read-only installed-package audit found pak12 matching delivered Test.36 at inspection time, so the new ZIP also carries Test.37's pending anchor correction. No installation or live game changes performed.

## Source extraction

Installed Dota contains `particles/units/heroes/hero_invoker_kid/invoker_kid_base_attack_all.vpcf_c` and its original child effects. `survey_elemental_shot_v38.py` extracts 20 ALL-related particles plus six current Deadlock tracer references into `assets/v38_reference/`. The combined attack root includes nine traveling cosmetic collections, four launch-related collections and a six-collection explosion hierarchy, plus the Dota homing/movement parent. Only the nine traveling cosmetic leaves and six impact collections are adapted. Dota's movement/attraction parent and bright launch flash are not imported.

Travel leaves: glow, glow_b, shimmer, electric, trail, flakes_c, sparks, steam and embers. They preserve actual source random colors, color fades, sequences and texture bytes. Three native cosmetic adapters route these under the existing Rem tracker. The native tracer root/tracker is neither overridden nor recompiled; the current live VPK bytes match the fresh reference snapshot. CP3 carries native projectile motion. All travel spawn transforms and the shimmer position lock are asserted at CP3 in compiled DATA, using CSDK-compatible legacy selectors to avoid another dropped-transform problem.

Twelve namespaced texture resources retain original Dota/Deadlock bytes. Two missing Dota light-flare references use neutral white stock flare equivalents (`aircraft_white_v3` / `particle_flare_006_white`) rather than the old blue placeholders, preserving warm/purple source tint. Sprites/ropes/trails explicitly use additive/self-lit rendering, retaining the earlier black-background fix. No new hand muzzle flash or light is enabled.

## Cleanup / impact separation

The previous Quas child collections have continuous emitters with no finite duration. That creates a plausible accumulation/stale-origin risk when a host endcap or pooled-instance cleanup is missed. Logs did not confirm this as the sole live cause. New cosmetic emitters stop after 0.5 s; travel lifetime initializers/defaults are capped at 0.75 s, and unconditional `C_OP_Decay` is present in every collection. Independent travel cleanup bound is 1.25 s. This generous emission window corresponds to about 80 m at the unchanged 6300 Source-unit/s native projectile speed; it changes only visuals, not range or damage.

Constructor-time `m_nInitialParticles=1` from Test.31 is removed. The two primary glows use ordinary zero-time instantaneous bursts, with regular CP3 initialization, plus finite continuous emission. No travel collection has children, forces, impact or launch/endcap effects. Only the stock `familiar_tracer_impact` weapon callback runs the separate ALL explosion hierarchy, with spawn/position-lock CPs remapped to CP0.

The impact wrapper no longer inherits its old 150-Source-unit spatial aggregation. It is a simple independent burst wrapper. This avoids separately generated hit events sharing that custom wrapper's origin. The ALL impact hierarchy is scaled by 0.35 * 0.6 = 0.21 relative to Dota; 0.35 remains the established projectile fit. Radius/spawn dimensions and supported velocities scale together. The deferred impact light's original alpha/intensity 4.0 becomes 2.4. Original colors/fades and burst counts are retained. The shared Rem hit hook covers enemy and surface hits.

The engine's authoritative projectile, weapon table, damage, speed, fire rate, ammo, spread and range remain untouched. Existing Invoker firing/impact audio is byte-identical. Native pooling/CP updates and sustained live firing still require an in-game check; this is a corrective test candidate, not a claim of reproducing/fixing the native symptom offline.

## Verification

`audit_elemental_shot_v38.py` decodes the actual compiled resources. Checks all source color initializers/fades, source texture bytes, actual CP3/CP0 spawn/lock bindings, finite emitters, lifetime caps/decay, separate travel/hit closures, absence of Dota motion/launch parent, 0.6 impact radii and light intensity, disabled hand flash, exact Test.37 hero and all unaffected resources. Four adapter replacements + 15 new particles + 12 textures = 31 changed/added resources. Total 2,273, with 2,242 byte-identical to Test.37. All character/book/neck/cloth/orb/helper/animation/voice/audio/gameplay assets remain exact, including the Test.37 anchor fix.

`review_shot_cleanup_v38.py` uses compiled rates, durations, max-particle limits, bursts and worst-case particle lifetimes. Four 180-second profiles at (12 shots/s, 30/60/144 Hz) and (30 shots/s, 60 Hz) total 11,880 shots, with one hit burst per shot. Late-window populations stay bounded and every profile clears fully after firing stops. It does not execute the native particle pool, renderer, physics or game callbacks. Reports `v38_content_audit.json`, `v38_compiled_particles.json`, `v38_cleanup_review.json`, `v38_package_audit.json`; dependency closure, packed bytes, VPK hash/CRC and single-VPK ZIP contents pass.

## Build / resume

Plan `config/runtime_v38_plan.json`, source/tuning `config/v38_elemental_shot.json`. Source addon `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_shot38`; compiled sibling under game/citadel_addons. Base `staging/v37_compiled`. Order: survey (if references need refreshing), `author_elemental_shot_v38.py`, `compile_elemental_shot_v38.py`, `stage_elemental_shot_v38.py`, `audit_elemental_shot_v38.py`, `review_shot_cleanup_v38.py`, `package_elemental_shot_v38.py`. Author resets the isolated game directory to the base, so compile all seeds afterward. Preserve typed resource annotations.

Import package `dist/young_invoker_rem_0.1.0-runtime-test.38-elemental-shot-cleanup.zip`; guide `dist/ELEMENTAL_PROJECTILE_TEST38.md`. Next: user enables only Test.38, restarts fully, fires through multiple magazines for 2–3 minutes at several distances, and checks both travel and impact location. If the live collapse persists, inspect actual native tracer CP3/endcap reuse and resource budgets rather than changing damage or animation clips. Test.37 is the projectile rollback; Test.36 has the reported orb-anchor problem and should not be re-enabled alongside Test.38.

Reference on continuous-emitter duration: the [Source 2 Viewer implementation](https://github.com/ValveResourceFormat/ValveResourceFormat/blob/master/ValveResourceFormat/Particles/Emitters/ContinuousEmitter.cs) documents zero duration as unbounded. The local checked-in source and actual compiled duration/lifetime values were used for the offline cleanup calculation.

Final VPK SHA256: `ae613a025dbc33ed2be8fec581091665dbafeed2c4d456a4bae1e9f56f7ce360`. Import ZIP size: 48,354,276 bytes.
