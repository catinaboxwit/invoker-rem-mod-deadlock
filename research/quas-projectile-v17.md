# Quas projectile port — 2026-11-05

User reports test.16's casting gesture is barely distinguishable, possibly limited by the stock firing layer, and requests Quas in place of the default projectile. Test.17 changes projectile visuals while preserving every test.16 resource.

## Actual installed hooks

Read-only extraction of `scripts/heroes.vdata_c` identifies `hero_familiar`'s primary as `ability_familiar_primary_weapon_bubblegun`. Its installed `scripts/abilities.vdata_c` assigns:

- `m_szBulletTravelTracerParticle` and primary `m_particle`: `particles/weapon_fx/familiar/familiar_tracer.vpcf`.
- `m_szMuzzleFlashEffectName`: `particles/weapon_fx/familiar/familiar_muzzle_flash.vpcf`.
- `m_strWeaponImpactEffect`: `particles/weapon_fx/familiar/familiar_tracer_impact.vpcf`.

Stock tracer root points to `familiar_tracer_track.vpcf`. That native tracker uses CP20 PositionLock, its own movement/radius/constraint curves, and `C_OP_SetChildControlPoints` publishing particle position/orientation into CP3. Its three visual children are `familiar_tracer_bullet`, `familiar_tracer_smoke`, `familiar_tracer_trail`.

The initial CSDK 13 tracker rebuild silently discarded the newer `m_TransformInput.m_nControlPoint=20` field. The full compiled comparison caught this. **The final package excludes any tracer root or tracker override.** Three zero-particle visual adapters replace only those existing children, distributing seven Quas travel effects. Rem's installed, current-format motion is preserved exactly; no independent Dota homing/velocity controller is imported.

## Persona visuals

Source: Dota `particles/units/heroes/hero_invoker_kid/invoker_kid_base_attack_quas.vpcf` and its recursively extracted dependencies.

- Travel: glow, shimmer, trail, smoke, steam, flakes, flakes_c. Retain their CP3 spawn/lock contract, color gradients, sprites/ropes and sequences.
- Launch: launch_flakes plus its flash, embers and bloom children. Remap their position/lock CP3/9 to the muzzle callback's CP0.
- Impact: explode and five children, remapped to impact CP0.
- Native Dota lengths/radii and initial velocity-noise extents scaled by 0.35. Preserve dimensionless radius multipliers and other art curves.
- 17 namespaced Quas particle sources, 3 canonical visual adapters, muzzle and impact parents = 22 compiled particle resources.
- 11 original Dota compiled textures copied under `materials/invoker_rem/quas_attack/` to preserve sprite-sheet metadata without overriding shared game textures. The glow source references nonexistent `materials/particles/light_flare/light_glow_01.vtex` and `light_flare_1.vtex` in both installed games. Substitute Dota `aircraft_blue.vtex` and `aircraft_blue2.vtex`, which other Quas children use.

All 75 test.16 resources are byte-identical. No model, physics, animation, skeleton, graph, helper, UI, weapon data, projectile speed/damage, hitbox, or sound resource is changed by test.17.

## Validation and limits

`reports/v17_particle_survey.json` records extracted original references; `reports/v17_primary_weapon_reference.txt` records the actual primary weapon hook. `config/runtime_v17_plan.json` records mappings and substitutions.

`reports/v17_package_audit.json` verifies the installed root → stock tracker → replacement visual children route; checks adapter child lists, CP3 publication, CP0 remaps for launch/impact, nonempty renderers and decay operators in the imported art, texture bytes, complete compiled reference closure against current stock, all baseline bytes, single-VPK ZIP layout, and packed resource contents. VPK CRC/hash output: `reports/v17_vpk_verify.log`.

The final full package has 108 resources (75 unchanged + 22 particles + 11 textures). No native particle simulation or live Deadlock test was performed. CP inheritance through the new cosmetic adapter collections, readable scale, effect cleanup and appearance need the user's live test. Textures and renderer formats parse/compile, but that is not proof of final engine appearance.

The [custom animation guide](https://deadlockmodding.pages.dev/modding-guides/Custom-animation-VmClip-guide), reviewed again for this request, recommends keeping stock FPS/duration/frame count to avoid issues. It does not establish a universal rule forbidding any longer animation overlay. Test.16 already matches the stock shot clip's 16 frames / 0.5-second duration. The user's subtle firing result does not identify whether masking, blending, IK or another graph layer dominates; further changes would need a separate controlled animation test. The same test.16 clip remains in test.17.

## Rebuild / resume

1. `python scripts/survey_quas_projectile_v17.py` — extracts installed reference closures into `assets/v17_reference`; does not edit Steam files. The primary-weapon reference is cut from `reports/v17_abilities_dump.txt`, produced from the original `scripts/abilities.vdata_c`.
2. `python scripts/prepare_quas_projectile_v17.py` — generates isolated sources/textures in `C:/dev/tools/Reduced_CSDK_13/{content,game}/citadel_addons/invoker_rem_quas17`. Do not include the discarded tracker probe from that addon.
3. `python scripts/compile_quas_projectile_v17.py` — force-compiles only the 22 final particle sources. Logs `reports/v17_compile_particle_*.log` and `v17_compile_all.log`.
4. `python scripts/build_quas_projectile_v17.py` — stages only explicitly owned final resources over test.16, audits, writes VPK/ZIP/manifest. Audit refuses unrelated staged files.

Final ZIP: `dist/young_invoker_rem_0.1.0-runtime-test.17-quas-projectile.zip`. VPK SHA256: `1765e80f07c3965e220b4019db7f3980444172554606b67b07f243f99c786bbb`. [Live test guide](../dist/QUAS_PROJECTILE_TEST17.md).

No game installation, upload or publication performed. Keep test.16/test.15 rollback packages. The heavier dragon remains from test.16; its upward-flop behavior has not received separate user confirmation.
